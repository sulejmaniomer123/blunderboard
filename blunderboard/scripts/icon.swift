import AppKit
let root=URL(fileURLWithPath:CommandLine.arguments[1]);try FileManager.default.createDirectory(at:root,withIntermediateDirectories:true)
let image=NSImage(size:NSSize(width:1024,height:1024));image.lockFocus()
NSColor(calibratedRed:0.07,green:0.11,blue:0.08,alpha:1).setFill();NSBezierPath(roundedRect:NSRect(x:0,y:0,width:1024,height:1024),xRadius:200,yRadius:200).fill()
NSColor(calibratedRed:0.79,green:0.93,blue:0.53,alpha:1).setFill();NSBezierPath(roundedRect:NSRect(x:110,y:110,width:804,height:804),xRadius:150,yRadius:150).fill()
let text="♞" as NSString;text.draw(at:NSPoint(x:195,y:160),withAttributes:[.font:NSFont.systemFont(ofSize:700),.foregroundColor:NSColor(calibratedRed:0.08,green:0.15,blue:0.1,alpha:1)])
image.unlockFocus()
for size in [16,32,128,256,512] {for scale in [1,2]{let pixels=size*scale;let bitmap=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:pixels,pixelsHigh:pixels,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!;NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:bitmap);image.draw(in:NSRect(x:0,y:0,width:pixels,height:pixels));NSGraphicsContext.restoreGraphicsState();let suffix=scale==2 ? "@2x":"";try bitmap.representation(using:.png,properties:[:])!.write(to:root.appendingPathComponent("icon_\(size)x\(size)\(suffix).png"))}}
