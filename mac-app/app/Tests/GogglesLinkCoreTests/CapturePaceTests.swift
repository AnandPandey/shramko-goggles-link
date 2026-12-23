import CoreMedia
import Testing
@testable import GogglesLinkCore

@Suite("The rate of the captured pictures")
struct CapturePaceTests {
    private func sent(_ framesPerSecond: Int, screen: Double, jitter: Double = 0, seconds: Int = 10) -> Int {
        var pace = CapturePace(framesPerSecond: framesPerSecond)
        return (0..<Int(screen) * seconds).filter { index in
            pace.takes(at: Double(index) / screen + (index.isMultiple(of: 2) ? 0 : -jitter))
        }.count
    }

    @Test("The system is asked for an interval shorter than one picture, so an early picture is not lost")
    func shorterInterval() {
        #expect(CMTimeGetSeconds(CapturePace.captureInterval(framesPerSecond: 100)) < 1.0 / 100)
        #expect(abs(CMTimeGetSeconds(CapturePace.captureInterval(framesPerSecond: 100)) - 1.0 / 120) < 1e-9)
        #expect(abs(CMTimeGetSeconds(CapturePace.captureInterval(framesPerSecond: 60)) - 1.0 / 72) < 1e-9)
    }

    @Test("A screen at the asked rate loses nothing, even with pictures that come 1 ms early")
    func sameRate() {
        #expect(sent(100, screen: 100) == 1000)
        #expect(sent(100, screen: 100, jitter: 0.001) >= 999)
        #expect(sent(60, screen: 60, jitter: 0.001) >= 599)
    }

    @Test("A faster screen gives the asked rate, not its own")
    func fasterScreen() {
        #expect((999...1001).contains(sent(100, screen: 120)))
        #expect((599...601).contains(sent(60, screen: 72)))
    }

    @Test("A pause saves up no burst")
    func noBurst() {
        var pace = CapturePace(framesPerSecond: 100)
        #expect(pace.takes(at: 0))
        #expect(pace.takes(at: 5))
        #expect(pace.takes(at: 5.001))
        #expect(!pace.takes(at: 5.002))
        #expect(!pace.takes(at: 5.009))
        #expect(pace.takes(at: 5.0101))
    }
}
