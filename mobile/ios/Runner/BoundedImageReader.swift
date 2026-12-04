import Foundation

/// Limit bytes while reading, not only from potentially stale file metadata.
enum BoundedImageReader {
  static let maximum = 2 * 1024 * 1024
  static func read(url: URL) throws -> Data {
    guard let input = InputStream(url: url) else { throw CocoaError(.fileReadUnknown) }
    return try read(input: input)
  }
  static func read(input: InputStream) throws -> Data {
    input.open()
    defer { input.close() }
    var result = Data(capacity: 16384)
    var buffer = [UInt8](repeating: 0, count: 16384)
    while true {
      let count = input.read(&buffer, maxLength: buffer.count)
      if count < 0 { throw CocoaError(.fileReadUnknown) }
      if count == 0 { return result }
      guard count <= maximum - result.count else { throw CocoaError(.fileReadTooLarge) }
      result.append(contentsOf: buffer.prefix(count))
    }
  }
}
