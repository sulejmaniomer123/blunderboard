import AppKit
import WebKit
import Darwin

final class AppDelegate: NSObject, NSApplicationDelegate, WKScriptMessageHandler, WKNavigationDelegate, WKUIDelegate, NSWindowDelegate {
  var window: NSWindow!
  var web: WKWebView!
  var worker: Process?
  var input: FileHandle?
  var buffer = Data()
  let reader = DispatchQueue(label: "audio.blunderboard.worker")
  var closingAllowed = false
  var ready = false
  var waiting: [[String: Any]] = []
  func applicationDidFinishLaunching(_ notification: Notification) {
    signal(SIGPIPE, SIG_IGN)
    let menu = NSMenu()
    let appItem = NSMenuItem(); menu.addItem(appItem)
    let appMenu = NSMenu(); appMenu.addItem(withTitle: "About Blunderboard", action: #selector(about), keyEquivalent: "")
    appMenu.addItem(.separator()); appMenu.addItem(withTitle: "Quit Blunderboard", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"); appItem.submenu = appMenu
    let edit = NSMenuItem(); menu.addItem(edit); let editMenu = NSMenu(title: "Edit")
    for (title, action, key) in [("Undo", "undo:", "z"),("Cut","cut:","x"),("Copy","copy:","c"),("Paste","paste:","v"),("Select All","selectAll:","a")] { editMenu.addItem(withTitle: title, action: Selector(action), keyEquivalent: key) }; edit.submenu = editMenu
    NSApp.mainMenu = menu
    let config = WKWebViewConfiguration()
    config.userContentController.add(self, name: "native")
    config.preferences.javaScriptCanOpenWindowsAutomatically = false
    web = WKWebView(frame: .zero, configuration: config)
    web.navigationDelegate = self
    web.uiDelegate = self
    window = NSWindow(contentRect: NSRect(x: 0,y: 0,width: 1400,height: 920), styleMask: [.titled,.closable,.miniaturizable,.resizable], backing: .buffered, defer: false)
    window.minSize = NSSize(width: 1050,height: 730); window.title = "Blunderboard"
    window.contentView = web; window.delegate = self; window.center(); window.makeKeyAndOrderFront(nil)
    NSApp.activate(ignoringOtherApps: true)
    do { try startWorker() } catch { showError(error.localizedDescription) }
    let root = Bundle.main.resourceURL!.appendingPathComponent("Web")
    web.loadFileURL(root.appendingPathComponent("index.html"), allowingReadAccessTo: root)
  }
  func startWorker() throws {
    let resources = Bundle.main.resourceURL!
    let p = Process(); let out = Pipe(), incoming = Pipe()
    p.executableURL = resources.appendingPathComponent("runtime/bin/python3.12")
    p.arguments = ["-u", resources.appendingPathComponent("backend/worker.py").path]
    p.environment = ["BLUNDERBOARD_DATA_DIR":FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent(Bundle.main.bundleIdentifier ?? "dev.blunderboard.mac").path, "PYTHONHOME":resources.appendingPathComponent("runtime").path, "PYTHONPATH":resources.appendingPathComponent("backend/vendor").path, "PYTHONDONTWRITEBYTECODE":"1", "LANG":"en_US.UTF-8", "PATH":"/usr/bin:/bin:/opt/homebrew/bin", "HOME":NSHomeDirectory(), "TMPDIR":NSTemporaryDirectory()]
    p.standardOutput = out; p.standardInput = incoming; p.standardError = FileHandle.standardError
    input = incoming.fileHandleForWriting
    out.fileHandleForReading.readabilityHandler = { [weak self] h in
      let bytes = h.availableData
      guard !bytes.isEmpty else { h.readabilityHandler = nil; return }
      self?.reader.async { [weak self] in
        guard let self = self else { return }; self.buffer.append(bytes)
        while let newline = self.buffer.firstIndex(of: 10) {
          let line = self.buffer.prefix(upTo: newline); self.buffer.removeSubrange(...newline)
          if let object = try? JSONSerialization.jsonObject(with: Data(line)) as? [String:Any] { DispatchQueue.main.async { self.deliver(object) } }
        }
      }
    }
    p.terminationHandler = { [weak self] _ in DispatchQueue.main.async { self?.deliver(["event":"workerError","error":"Chess worker stopped. Reopen the app to restart it."]) } }
    try p.run(); worker = p
  }
  func deliver(_ object: [String:Any]) {
    guard ready else { waiting.append(object); return }
    guard let data = try? JSONSerialization.data(withJSONObject: object), let json = String(data:data,encoding:.utf8) else { return }
    web.evaluateJavaScript("window.receive(\(json))", completionHandler: nil)
  }
  func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
    let alert=NSAlert(); alert.messageText="Blunderboard"; alert.informativeText=message
    alert.addButton(withTitle:"Continue"); alert.addButton(withTitle:"Cancel")
    completionHandler(alert.runModal() == .alertFirstButtonReturn)
  }
  func send(_ object: [String:Any]) {
    guard worker?.isRunning == true else { deliver(["id":object["id"] ?? NSNull(),"error":"Chess worker is unavailable. Reopen the app."]); return }
    guard let data = try? JSONSerialization.data(withJSONObject: object) else { return }
    do { try input?.write(contentsOf: data + Data([10])) } catch { deliver(["id":object["id"] ?? NSNull(),"error":error.localizedDescription]) }
  }
  func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
    guard message.frameInfo.isMainFrame, let data = message.body as? [String:Any], let action = data["action"] as? String else { return }
    switch action {
    case "ready": ready = true; waiting.forEach(deliver); waiting.removeAll()
    case "openPGN":
      let panel = NSOpenPanel(); panel.allowsMultipleSelection = false; panel.message = "Choose a PGN file (up to 8 MB)."
      guard panel.runModal() == .OK, let url = panel.url else { return }
      do {
        let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? 0
        guard size <= 8_388_608 else { throw NSError(domain:"Blunderboard",code:1,userInfo:[NSLocalizedDescriptionKey:"Choose a PGN smaller than 8 MB."]) }
        let bytes = try Data(contentsOf:url)
        let text = String(data:bytes,encoding:.utf8) ?? String(data:bytes,encoding:.isoLatin1) ?? ""
        deliver(["event":"filePGN","text":text,"name":url.lastPathComponent])
      } catch { showError(error.localizedDescription) }
    case "copyFEN":
      if let text = data["text"] as? String { NSPasteboard.general.clearContents(); NSPasteboard.general.setString(text, forType: .string); deliver(["event":"copied"]) }
    case "savePGN":
      let panel = NSSavePanel(); panel.nameFieldStringValue = "Blunderboard-game.pgn"
      guard panel.runModal() == .OK, let url = panel.url, let text = data["text"] as? String else { return }
      do { try text.write(to:url,atomically:true,encoding:.utf8); deliver(["event":"saved"]) } catch { showError(error.localizedDescription) }
    case "chooseEngine":
      let panel = NSOpenPanel(); panel.message = "Choose a trusted executable UCI engine for this Mac. It will run on your computer."
      guard panel.runModal() == .OK, let url = panel.url else { return }
      deliver(["event":"engineFile","path":url.path,"name":url.lastPathComponent])
    default: send(data)
    }
  }
  func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
    guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
    let allowed = Bundle.main.resourceURL!.appendingPathComponent("Web/index.html").standardizedFileURL
    decisionHandler(url.isFileURL && url.standardizedFileURL == allowed ? .allow : .cancel)
  }
  func showError(_ text: String) { let alert=NSAlert(); alert.messageText="Blunderboard"; alert.informativeText=text; alert.runModal() }
  @objc func about() { showError("Blunderboard 1.0.0\nLocal chess, PGN review and UCI engines.\nIncludes Stockfish 19 and God Of Blunder 1234.\nGPL-3.0-or-later; third-party notices are included in the app Resources/Licenses folder.") }
  func confirmClose(_ completion: @escaping (Bool)->Void) {
    web.evaluateJavaScript("window.hasUnsavedGame ? window.hasUnsavedGame() : false") { value, error in
      guard (value as? Bool) == true else { completion(true); return }
      let alert=NSAlert(); alert.messageText="Quit with unsaved game changes?"
      alert.informativeText="Choose Cancel, then Save game to your library or Export PGN to keep these changes. The recovery slot keeps only the latest game."
      alert.addButton(withTitle:"Quit without saving"); alert.addButton(withTitle:"Cancel")
      completion(alert.runModal() == .alertFirstButtonReturn)
    }
  }
  func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply {
    if closingAllowed { return .terminateNow }
    confirmClose { allowed in self.closingAllowed=allowed; sender.reply(toApplicationShouldTerminate:allowed) }
    return .terminateLater
  }
  func windowShouldClose(_ sender:NSWindow)->Bool {
    if closingAllowed { return true }
    confirmClose { allowed in if allowed { self.closingAllowed=true; sender.close(); NSApp.terminate(nil) } }
    return false
  }
  func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool { true }
  func applicationWillTerminate(_ notification:Notification) { send(["action":"quit"]); input?.closeFile(); if let p=worker,p.isRunning { DispatchQueue.global().asyncAfter(deadline:.now()+1) { if p.isRunning { p.terminate() } } } }
}
let app = NSApplication.shared
let delegate = AppDelegate(); app.delegate = delegate
app.setActivationPolicy(.regular); app.run()
