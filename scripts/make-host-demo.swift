// Turn labeled host-render PNGs into a slideshow; never a claimed device recording.
import Foundation
import ImageIO
import UniformTypeIdentifiers
let arguments = CommandLine.arguments
if arguments.count < 4 {
    fputs("Usage: swift make-host-demo.swift OUTPUT.gif INPUT.png INPUT.png [...]\n", stderr)
    exit(2)
}
let files = Array(arguments.dropFirst(2))
guard let destination = CGImageDestinationCreateWithURL(URL(fileURLWithPath: arguments[1]) as CFURL, UTType.gif.identifier as CFString, files.count, nil) else { exit(1) }
CGImageDestinationSetProperties(destination, [kCGImagePropertyGIFDictionary: [kCGImagePropertyGIFLoopCount: 0]] as CFDictionary)
for file in files {
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: file) as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { exit(1) }
    CGImageDestinationAddImage(destination, image, [kCGImagePropertyGIFDictionary: [kCGImagePropertyGIFDelayTime: 2.5]] as CFDictionary)
}
if !CGImageDestinationFinalize(destination) { exit(1) }
