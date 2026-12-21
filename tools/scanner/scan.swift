// The studio's scanner: Apple's Object Capture, which comes with macOS 14.
//
//   scan FRAMES OUT.usdz    a textured model of what the pictures circle round
//
// Built by bin/setup-scanner into cache/scanner/scan. It prints "progress N" as it goes, and exits non-zero on
// failure.
import Foundation
import RealityKit

func fail(_ text: String) -> Never {
    FileHandle.standardError.write((text + "\n").data(using: .utf8)!)
    exit(1)
}

func say(_ text: String) {
    print(text)
    fflush(stdout)
}

func build(_ frames: URL, _ output: URL) {
    guard PhotogrammetrySession.isSupported else { fail("This Mac can't scan: Object Capture isn't supported.") }
    var setup = PhotogrammetrySession.Configuration()
    setup.featureSensitivity = .high
    setup.sampleOrdering = .sequential
    setup.isObjectMaskingEnabled = true
    let session: PhotogrammetrySession
    do { session = try PhotogrammetrySession(input: frames, configuration: setup) } catch { fail("\(error)") }
    Task {
        do {
            for try await output in session.outputs {
                switch output {
                case .requestProgress(_, let fraction): say("progress \(Int(fraction * 100))")
                case .requestError(_, let error): fail("The scan failed: \(error)")
                case .processingComplete: exit(0)
                default: break
                }
            }
        } catch { fail("\(error)") }
    }
    do { try session.process(requests: [.modelFile(url: output, detail: .medium)]) } catch { fail("\(error)") }
    RunLoop.main.run()
}

let args = CommandLine.arguments
guard args.count == 3 else { fail("scan FRAMES OUT.usdz") }
build(URL(fileURLWithPath: args[1]), URL(fileURLWithPath: args[2]))
