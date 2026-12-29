// Real WebKit (WKWebView, the engine the macOS app uses) layout probe.
// Usage: webkit_layout_probe <page.html> [width]; prints one JSON line of #insp/#map bounds per inspector state.
import WebKit
import AppKit

let states = ["", "<div class=sect><h2>x</h2></div>", "<div class=hint>pick</div>", "", "<div class=sect><h2>y</h2></div>"]
let measure = "(()=>{const r=document.getElementById('insp').getBoundingClientRect(),m=document.getElementById('map').getBoundingClientRect();const map=document.getElementById('map');return JSON.stringify({map_w:Math.round(m.width),map_y:Math.round(m.y),map_sw:map.scrollWidth,map_cw:map.clientWidth,insp_x:Math.round(r.x),insp_y:Math.round(r.y),insp_w:Math.round(r.width)})})()"

// Detached view: no window is shown, the app never activates, and the shared desktop and pointer stay untouched.
NSApplication.shared.setActivationPolicy(.prohibited)

class Probe: NSObject, WKNavigationDelegate {
  var web: WKWebView!
  var index = 0
  func start() {
    let width = CommandLine.arguments.count > 2 ? Double(CommandLine.arguments[2]) ?? 1446 : 1446
    web = WKWebView(frame: NSRect(x: 0, y: 0, width: width, height: 870))
    web.navigationDelegate = self
    web.loadFileURL(URL(fileURLWithPath: CommandLine.arguments[1]), allowingReadAccessTo: URL(fileURLWithPath: "/"))
  }
  // Change only #insp's children, as the app does, then read layout without forcing other restyles.
  func step() {
    if index == states.count { exit(0) }
    let html = states[index].replacingOccurrences(of: "'", with: "\\'")
    web.evaluateJavaScript("document.getElementById('insp').innerHTML='\(html)';1") { _, _ in
      DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
        self.web.evaluateJavaScript(measure) { result, _ in
          print(result as? String ?? "{}")
          self.index += 1
          self.step()
        }
      }
    }
  }
  func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) { step() }
}

let probe = Probe()
probe.start()
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { exit(2) }
NSApplication.shared.run()
