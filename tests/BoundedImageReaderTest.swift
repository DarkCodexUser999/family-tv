import Foundation

final class BrokenInput: InputStream {
  private(set) var closed = false
  init() { super.init(data: Data()) }
  override func open() {}
  override func read(_ buffer: UnsafeMutablePointer<UInt8>, maxLength len: Int) -> Int { return -1 }
  override func close() { closed = true }
}
@main struct ReaderTests {
  static func main() throws {
    for count in [0, 1, 16383, 16384, 16385, BoundedImageReader.maximum] {
      let bytes = Data(repeating: 93, count: count)
      let actual = try BoundedImageReader.read(input: InputStream(data: bytes))
      precondition(actual == bytes)
    }
    do {
      _ = try BoundedImageReader.read(input: InputStream(data: Data(repeating: 1, count: BoundedImageReader.maximum + 1)))
      fatalError("Oversized stream accepted")
    } catch let error as CocoaError { precondition(error.code == .fileReadTooLarge) }
    let broken = BrokenInput()
    do { _ = try BoundedImageReader.read(input: broken); fatalError("Read failure ignored") }
    catch let error as CocoaError { precondition(error.code == .fileReadUnknown) }
    precondition(broken.closed)
    print("PASS: actual Swift reader exact bounds, chunk boundaries, oversize, failed stream and cleanup")
  }
}
