// Prints the CGWindowID of the largest normal window owned by <pid>, for `screencapture -l`.
import CoreGraphics
import Foundation

guard CommandLine.arguments.count == 2, let pid = Int(CommandLine.arguments[1]) else {
  FileHandle.standardError.write("usage: find-browser-window-id <pid>\n".data(using: .utf8)!)
  exit(2)
}
let windows = CGWindowListCopyWindowInfo([.optionAll, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
let candidates = windows.filter {
  ($0[kCGWindowOwnerPID as String] as? Int) == pid && ($0[kCGWindowLayer as String] as? Int) == 0
}
let area: ([String: Any]) -> Double = {
  let bounds = $0[kCGWindowBounds as String] as? [String: Double] ?? [:]
  return (bounds["Width"] ?? 0) * (bounds["Height"] ?? 0)
}
guard let window = candidates.max(by: { area($0) < area($1) }), let id = window[kCGWindowNumber as String] as? Int else {
  FileHandle.standardError.write("no window for pid \(pid)\n".data(using: .utf8)!)
  exit(1)
}
print(id)
