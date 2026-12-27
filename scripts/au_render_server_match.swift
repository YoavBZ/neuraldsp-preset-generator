// The render server for Tone King Imperial MKII X (learn/tk_render.py). Morgan has its own, learn/au_render_server_bounded.swift.
//
// How it works. Three things make the running plugin mute itself on the audio thread and wait for its main thread to finish: a new
// instance's own start, a state that changes the amp's channel, and a state that switches the post-FX section off. In a live host
// that takes a few milliseconds. This process renders faster than real time with its main thread busy, so the change would never
// finish and every render would be silent.
// Audio Units have a property for a host like this: a host that renders offline says so before it allocates
// (AUAudioUnit.isRenderingOffline, kAudioUnitProperty_OfflineRender). Told so, the plugin finishes the change inside its own
// render calls. So one state write is enough, with no repeats, no main-loop turns and no waits (measured 2026-12-24, 626 renders).
//
// The order of one command (`open`, `load`): a new instance, offline; the state, once; allocate; a quiet tone until the plugin
// sounds, its own sign that the change is done; then allocate again, so that every modulator starts with the whole new setup and
// not a few blocks into it. The new instance is what makes a render independent of the ones before: the chorus, doubler, delay
// and reverb run on through reset() and through a reallocation. `--reuse` keeps one instance, for measuring that.
//
// MATCH-ONLY BEGIN (header)
// This is `match`'s copy (match/renderer_offline.py, Morgan Amps Suite X). It is scripts/au_render_server_offline.swift with one
// difference, in the MATCH-ONLY blocks: a state that gives no sound on the tone within READY_LIMIT blocks is rendered all the same,
// after the same allocation as a ready one, and every reply says whether the tone sounded ("tone_sounded"). On Morgan such a state
// can be a valid one (noise gate at 0 dB with the effects section off, 2026-12-26), and a played DI may well sound through it. The
// caller judges the render. A state that sounds on the tone takes the same steps as there. The next paragraph is that server's and does not hold here.
// The two files merge once the Tone King freeze ends; until then tests/test_renderer_offline.py pins the difference.
//
// MATCH-ONLY END
// A plugin that does not sound within READY_LIMIT blocks is not ready: the error starts with NOT READY, and there is no render. That
// is the plugin's or this server's fault, whatever the settings: with the amp on its own hiss is enough, and no setting tried stays
// silent on the tone (13 extremes, 2026-12-24).
//
// A caller must keep a pre-roll: every render starts with 1,280 exact zeros (27 ms), because the plugin does after each allocation.
// The tone and the block that ends it are part of the sound with delay, reverb or chorus on: a change to them is another server.
//
// Protocol, state editing, excitation and output are the bounded server's. `isolate` and `realloc` are accepted and mean nothing.

import AVFoundation
import AudioToolbox
import Darwin
import Foundation

func fourCC(_ s: String) -> OSType {
    var r: OSType = 0
    for b in s.utf8.prefix(4) { r = (r << 8) | OSType(b) }
    return r
}

func ms(_ from: DispatchTime, _ to: DispatchTime) -> Double {
    Double(to.uptimeNanoseconds &- from.uptimeNanoseconds) / 1e6
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(2)
}

/// One JSON object per line, flushed immediately: a caller drives this
/// interactively and must not wait on a buffer to fill.
func reply(_ fields: [String]) {
    FileHandle.standardOutput.write(("{" + fields.joined(separator: ",") + "}\n").data(using: .utf8)!)
}

// A JSON string literal. Every reply is one line of JSON, so a path or name with a
// quote, a backslash or a control character in it must not end the string early
// or split the reply across lines.
func quoted(_ s: String) -> String {
    var out = "\""
    for scalar in s.unicodeScalars {
        switch scalar {
        case "\"": out += "\\\""
        case "\\": out += "\\\\"
        case "\n": out += "\\n"
        case "\r": out += "\\r"
        case "\t": out += "\\t"
        default:
            if scalar.value < 0x20 {
                out += String(format: "\\u%04x", scalar.value)
            } else {
                out.unicodeScalars.append(scalar)
            }
        }
    }
    return out + "\""
}

// An XML element or attribute name as the plugin's state spells them: a letter or
// underscore, then letters, digits, `_`, `-` or `.`. The empty module means the
// state's root element.
func isXMLName(_ s: String, allowEmpty: Bool) -> Bool {
    if s.isEmpty { return allowEmpty }
    return s.range(of: "^[A-Za-z_][A-Za-z0-9_.-]*$", options: .regularExpression) != nil
}

// A value as it has to appear inside a double-quoted XML attribute. Escaped per
// Unicode scalar, not per Character: a quote followed by a combining mark is one
// Character that is not equal to a quote, and would go out unescaped.
func xmlEscaped(_ s: String) -> String {
    var out = ""
    for scalar in s.unicodeScalars {
        switch scalar {
        case "&": out += "&amp;"
        case "<": out += "&lt;"
        case ">": out += "&gt;"
        case "\"": out += "&quot;"
        case "'": out += "&apos;"
        default: out.unicodeScalars.append(scalar)
        }
    }
    return out
}

// --- arguments --------------------------------------------------------------
var reuseInstance = false
var args: [String] = []
var defaultSettleMicroseconds: UInt32 = 0
var argIndex = 0
let rawArgs = CommandLine.arguments
while argIndex < rawArgs.count {
    if rawArgs[argIndex] == "--settle" {
        guard argIndex + 1 < rawArgs.count, let value = Double(rawArgs[argIndex + 1]), value >= 0 else {
            fail("--settle needs a non-negative number of milliseconds")
        }
        defaultSettleMicroseconds = UInt32(value * 1000.0)
        argIndex += 2
    } else if rawArgs[argIndex] == "--reuse" {
        reuseInstance = true
        argIndex += 1
    } else {
        args.append(rawArgs[argIndex])
        argIndex += 1
    }
}
guard args.count >= 4 else {
    fail("usage: au_render_server <type> <sub> <manu> [--settle ms] < commands.jsonl")
}

let startup = DispatchTime.now()
let desc = AudioComponentDescription(
    componentType: fourCC(args[1]), componentSubType: fourCC(args[2]),
    componentManufacturer: fourCC(args[3]), componentFlags: 0, componentFlagsMask: 0)

let sampleRate = 48000.0
let frames: AUAudioFrameCount = 512
let format = AVAudioFormat(standardFormatWithSampleRate: sampleRate, channels: 2)!

/// A new instance that knows it is rendering offline, its resources not yet allocated.
func open() -> AUAudioUnit {
    let sem = DispatchSemaphore(value: 0)
    var made: AUAudioUnit!
    AUAudioUnit.instantiate(with: desc, options: []) { au, e in
        made = au
        if let e { fail("instantiate: \(e)") }
        sem.signal()
    }
    sem.wait()
    try! made.inputBusses[0].setFormat(format)
    try! made.outputBusses[0].setFormat(format)
    made.inputBusses[0].isEnabled = true
    made.outputBusses[0].isEnabled = true
    made.maximumFramesToRender = frames
    made.isRenderingOffline = true
    return made
}
var unit: AUAudioUnit! = open()
let instantiateMs = ms(startup, DispatchTime.now())

// The component's own version, in the same dotted form `auval` prints. A render
// is identified by the plugin that made it — `match/renderer.py` puts this in the
// cache key rather than beside it, so a plugin update invalidates every entry
// instead of silently serving audio the installed version would not produce.
var componentVersion = "unknown"
var rawVersion: UInt32 = 0
if AudioComponentGetVersion(unit.component, &rawVersion) == noErr {
    componentVersion = "\((rawVersion >> 16) & 0xffff).\((rawVersion >> 8) & 0xff).\(rawVersion & 0xff)"
}

guard let baseState = unit.fullState, let baseBlob = baseState["jucePluginState"] as? Data else {
    fail("plugin returned no jucePluginState")
}

// The live state of an XML-state plugin is a length-framed header, an XML
// document, and a trailer. Split it once; every command re-edits the pristine
// document rather than the previous command's output, so renders do not depend
// on the order they were asked for.
let baseBytes = [UInt8](baseBlob)
var baseHeader: [UInt8] = []
var baseTrailer: [UInt8] = []
var baseDocument: String? = nil
if let xmlStart = baseBytes.firstRange(of: Array("<?xml".utf8))?.lowerBound {
    baseHeader = Array(baseBytes[0..<xmlStart])
    var documentEnd = baseBytes.count
    while documentEnd > xmlStart, baseBytes[documentEnd - 1] == 0 { documentEnd -= 1 }
    baseTrailer = Array(baseBytes[documentEnd...])
    baseDocument = String(decoding: baseBytes[xmlStart..<documentEnd], as: UTF8.self)
}

// --- one-time render setup --------------------------------------------------
let outBuffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: frames)!

/// About a second of audio. A limit and not a wait: a change takes the plugin a few blocks.
let READY_LIMIT = 94
let QUIET: Float = 0.001

enum Loaded {
    case sounds(Int)             // after so many blocks
    case notReady                // no sound within READY_LIMIT blocks
    case failed(OSStatus)        // a block did not render
}

/// Loads `state` and leaves the unit ready to render it. The render's first 1,280 samples are zeros all the same (the header).
func load(_ state: [String: Any]) -> Loaded {
    unit.deallocateRenderResources()
    unit.fullState = state
    try! unit.allocateRenderResources()
    unit.reset()
    var at = 0
    // A quiet tone and not silence: with the amp section off, silence in is silence out.
    let tone: AURenderPullInputBlock = { _, _, frameCount, _, audioBufferList in
        for buffer in UnsafeMutableAudioBufferListPointer(audioBufferList) {
            let ptr = buffer.mData!.assumingMemoryBound(to: Float.self)
            for f in 0..<Int(frameCount) { ptr[f] = QUIET * Float(sin(2.0 * Double.pi * 440.0 * Double(at + f) / sampleRate)) }
        }
        at += Int(frameCount)
        return noErr
    }
    var time = AudioTimeStamp()
    time.mFlags = .sampleTimeValid
    for block in 1...READY_LIMIT {
        var flags = AudioUnitRenderActionFlags()
        outBuffer.frameLength = frames
        let status = unit.renderBlock(&flags, &time, frames, 0, outBuffer.mutableAudioBufferList, tone)
        if status != noErr { return .failed(status) }
        time.mSampleTime += Double(frames)
        let sounds = (0..<Int(format.channelCount)).contains { c in (0..<Int(frames)).contains { outBuffer.floatChannelData![c][$0] != 0 } }
        if sounds {
            unit.deallocateRenderResources()
            try! unit.allocateRenderResources()
            unit.reset()
            return .sounds(block)
        }
    }
    // MATCH-ONLY BEGIN (allocate as after a sound)
    unit.deallocateRenderResources()
    try! unit.allocateRenderResources()
    unit.reset()
    // MATCH-ONLY END
    return .notReady
}

// --- excitation -------------------------------------------------------------
// Cached by description: a search renders hundreds of parameter sets through
// the same DI, and decoding it every time would be most of the wall clock.
// BOUNDED-CACHE BEGIN (declaration)
var excitationCache: [String: [[Float]]] = [:]
let EXCITATION_CACHE_KEPT = 4
var excitationOrder: [String] = []           // least recently used first

func touchExcitation(_ key: String) {
    if let at = excitationOrder.firstIndex(of: key) { excitationOrder.remove(at: at) }
    excitationOrder.append(key)
    while excitationOrder.count > EXCITATION_CACHE_KEPT {
        excitationCache.removeValue(forKey: excitationOrder.removeFirst())
    }
}
// BOUNDED-CACHE END (declaration)

func generated(_ excitation: String, _ amplitude: Float) -> [[Float]] {
    let total = Int(sampleRate * 2.0)
    var seed: UInt64 = 0x5eed_1234_abcd_0001
    func nextFloat() -> Float {
        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17
        return Float(Double(seed >> 11) / Double(1 << 53)) * 2.0 - 1.0
    }
    var samples = [Float](repeating: 0, count: total)
    if excitation.hasPrefix("sine:") {
        let freq = Double(excitation.dropFirst(5)) ?? 220.0
        for i in 0..<total {
            samples[i] = Float(sin(2.0 * Double.pi * freq * Double(i) / sampleRate)) * amplitude
        }
    } else {
        for i in 0..<total { samples[i] = nextFloat() * amplitude }
    }
    return [samples]
}

/// Read a whole file, looping until it is consumed.
///
/// `AVAudioFile.read(into:)` fills *up to* the buffer's capacity and routinely
/// stops short: asked for all 144000 frames of a 3-second file in one call it
/// returns 143340, and the shortfall varies with the length. Reading once and
/// trusting `frameLength` therefore truncated every `--input` render by a few
/// hundred frames — silently, and by a different amount for every DI. That is the
/// path a search runs on, so the loop is the whole point of this function.
func fromFile(_ path: String, _ amplitude: Float) -> [[Float]]? {
    guard let file = try? AVAudioFile(forReading: URL(fileURLWithPath: path)) else { return nil }
    let inputFormat = file.processingFormat
    let channelCount = Int(inputFormat.channelCount)
    guard inputFormat.sampleRate == sampleRate, file.length > 0, channelCount > 0,
        let buffer = AVAudioPCMBuffer(pcmFormat: inputFormat, frameCapacity: 8192)
    else { return nil }

    var channels = [[Float]](repeating: [], count: channelCount)
    for channel in 0..<channelCount {
        channels[channel].reserveCapacity(Int(file.length))
    }
    while file.framePosition < file.length {
        guard (try? file.read(into: buffer)) != nil, buffer.frameLength > 0,
            let samples = buffer.floatChannelData
        else { break }
        for channel in 0..<channelCount {
            for f in 0..<Int(buffer.frameLength) {
                channels[channel].append(samples[channel][f] * amplitude)
            }
        }
    }
    // A partial read is worse than none: it would render the front of the DI and
    // report success, and every measurement downstream would be of a signal the
    // caller did not supply.
    guard channels[0].count == Int(file.length) else { return nil }
    return channels
}

// --- command loop -----------------------------------------------------------
reply(["\"ready\":true", "\"instantiate_ms\":\(String(format: "%.3f", instantiateMs))",
       "\"xml_state\":\(baseDocument != nil)", "\"version\":\(quoted(componentVersion))"])

while let line = readLine(strippingNewline: true) {
    if line.trimmingCharacters(in: .whitespaces).isEmpty { continue }
    let commandStart = DispatchTime.now()

    guard let data = line.data(using: .utf8),
        let command = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any]
    else {
        reply(["\"ok\":false", "\"error\":\"line is not a JSON object\""])
        continue
    }
    if command["quit"] as? Bool == true {
        // Some Audio Units block for seconds while Swift tears the instance down
        // after this loop returns. The process owns no persistent state and the
        // caller has already received every render reply, so explicit process
        // termination is both the intended lifetime boundary and much faster.
        // `_exit` deliberately skips process-wide teardown handlers. `exit`
        // still ran the Audio Unit's slow teardown path on these plugins.
        _exit(0)
    }
    guard let outPath = command["out"] as? String else {
        reply(["\"ok\":false", "\"error\":\"command needs an out path\""])
        continue
    }
    let amplitude = Float((command["amplitude"] as? NSNumber)?.doubleValue ?? 0.25)
    let excitation = command["excitation"] as? String ?? "noise"
    let settle = (command["settle"] as? NSNumber).map { UInt32($0.doubleValue * 1000.0) }
        ?? defaultSettleMicroseconds

    // --- build this command's state -----------------------------------------
    var state = baseState
    if let statePath = command["state"] as? String {
        guard let blob = try? Data(contentsOf: URL(fileURLWithPath: statePath)) else {
            reply(["\"ok\":false", "\"error\":\(quoted("could not read \(statePath)"))"])
            continue
        }
        state["jucePluginState"] = blob
    } else if let document = baseDocument {
        var edited = document
        var failure: String? = nil
        for case let edit as [String: Any] in (command["edits"] as? [Any] ?? []) {
            guard let module = edit["module"] as? String, let key = edit["key"] as? String else {
                failure = "an edit needs a module and a key"
                break
            }
            let value: String
            if let text = edit["value"] as? String {
                value = text
            } else if let number = edit["value"] as? NSNumber {
                value = number.stringValue
            } else {
                failure = "edit \(module)/\(key) needs a string or number value"
                break
            }
            // Names go into regular expressions and values into an XML attribute,
            // so neither may carry syntax of its own: an unescaped name could
            // crash this server or match the wrong element, and an unescaped value
            // could end the attribute early and corrupt the state.
            guard isXMLName(module, allowEmpty: true), isXMLName(key, allowEmpty: false) else {
                failure = "edit \(module)/\(key) is not an XML element and attribute name"
                break
            }
            let ns = edited as NSString
            // The name ends where the tag's whitespace, `/` or `>` begins, and the
            // attribute starts after whitespace: `\b` would let `sw50r` match
            // `<sw50r-x` now that names may hold `-` and `.`.
            let elementPattern = module.isEmpty
                ? "<[A-Za-z_][^>]*>"
                : "<\(NSRegularExpression.escapedPattern(for: module))(?=[\\s/>])[^>]*>"
            let elementRE = try! NSRegularExpression(pattern: elementPattern)
            guard let element = elementRE.firstMatch(
                in: edited, range: NSRange(location: 0, length: ns.length))
            else {
                failure = "no <\(module)> element in the plugin's state"
                break
            }
            let keyRE = try! NSRegularExpression(
                pattern: "(?<=\\s)\(NSRegularExpression.escapedPattern(for: key))=\"([^\"]*)\"")
            guard let match = keyRE.firstMatch(in: edited, range: element.range) else {
                failure = "no \(key) attribute on <\(module)>"
                break
            }
            edited = ns.replacingCharacters(in: match.range(at: 1), with: xmlEscaped(value))
        }
        if let failure {
            reply(["\"ok\":false", "\"error\":\(quoted(failure))"])
            continue
        }
        // Writing a control on an amp that is not selected is a silent no-op,
        // so the caller says which amp this parameter set is about.
        if let amp = command["selectAmp"] as? NSNumber {
            let ampRE = try! NSRegularExpression(pattern: "selectedAmp=\"[^\"]*\"")
            edited = ampRE.stringByReplacingMatches(
                in: edited, range: NSRange(location: 0, length: (edited as NSString).length),
                withTemplate: "selectedAmp=\"\(amp.stringValue)\"")
        }
        if command["gateOff"] as? Bool == true {
            edited = edited.replacingOccurrences(of: "gateActive=\"true\"", with: "gateActive=\"false\"")
        }
        var header = baseHeader
        let length = UInt32(Array(edited.utf8).count)
        if header.count >= 8 {
            header[4] = UInt8(length & 0xff); header[5] = UInt8((length >> 8) & 0xff)
            header[6] = UInt8((length >> 16) & 0xff); header[7] = UInt8((length >> 24) & 0xff)
        }
        state["jucePluginState"] = Data(header) + Data(edited.utf8) + Data(baseTrailer)
    } else if command["edits"] != nil {
        reply(["\"ok\":false", "\"error\":\"this plugin's state is not XML; pass state instead of edits\""])
        continue
    }

    let stateStart = DispatchTime.now()
    if !reuseInstance {
        unit.deallocateRenderResources()
        unit = nil
        unit = open()
    }
    let readyBlocks: Int
    // MATCH-ONLY BEGIN (say so)
    var toneSounded = true
    // MATCH-ONLY END
    switch load(state) {
    case .sounds(let blocks):
        readyBlocks = blocks
    case .failed(let status):
        reply(["\"ok\":false", "\"error\":\"the plugin did not render after its state was written: \(status)\""])
        continue
    case .notReady:
        // MATCH-ONLY BEGIN (render it all the same)
        readyBlocks = READY_LIMIT
        toneSounded = false
        // MATCH-ONLY END
    }
    let stateMs = ms(stateStart, DispatchTime.now())
    if settle > 0 { usleep(settle) }

    // --- excitation ---------------------------------------------------------
    let inputPath = command["input"] as? String
    let cacheKey = "\(inputPath ?? excitation)|\(amplitude)"
    var channels = excitationCache[cacheKey]
    let excitationStart = DispatchTime.now()
    if channels == nil {
        if let inputPath {
            guard let loaded = fromFile(inputPath, amplitude) else {
                reply(["\"ok\":false",
                       "\"error\":\(quoted("could not read \(inputPath) as \(Int(sampleRate)) Hz audio"))"])
                continue
            }
            channels = loaded
        } else {
            channels = generated(excitation, amplitude)
        }
        excitationCache[cacheKey] = channels
    }
    // BOUNDED-CACHE BEGIN (use)
    touchExcitation(cacheKey)
    // BOUNDED-CACHE END (use)
    let excitationMs = ms(excitationStart, DispatchTime.now())
    let source = channels!
    let total = source[0].count

    // --- render -------------------------------------------------------------
    var cursor = 0
    let inputBlock: AURenderPullInputBlock = { _, _, frameCount, _, audioBufferList in
        let abl = UnsafeMutableAudioBufferListPointer(audioBufferList)
        for (index, buffer) in abl.enumerated() {
            let channel = source[min(index, source.count - 1)]
            let ptr = buffer.mData!.assumingMemoryBound(to: Float.self)
            for f in 0..<Int(frameCount) {
                ptr[f] = (cursor + f) < total ? channel[cursor + f] : 0
            }
        }
        cursor += Int(frameCount)
        return noErr
    }

    var file: AVAudioFile?
    do {
        file = try AVAudioFile(forWriting: URL(fileURLWithPath: outPath), settings: format.settings,
                               commonFormat: .pcmFormatFloat32, interleaved: false)
    } catch {
        reply(["\"ok\":false", "\"error\":\(quoted("could not open \(outPath) for writing"))"])
        continue
    }

    var flags = AudioUnitRenderActionFlags()
    var timestamp = AudioTimeStamp()
    timestamp.mFlags = .sampleTimeValid

    // Optionally render and discard first, so anything the plugin smooths
    // towards its new setting has arrived before the audio that gets kept.
    if let warmup = command["warmup"] as? NSNumber, warmup.doubleValue > 0 {
        let discard = Int(warmup.doubleValue * sampleRate)
        var done = 0
        while done < discard {
            flags = AudioUnitRenderActionFlags()
            outBuffer.frameLength = frames
            _ = unit.renderBlock(&flags, &timestamp, frames, 0,
                                 outBuffer.mutableAudioBufferList, inputBlock)
            timestamp.mSampleTime += Double(frames)
            done += Int(frames)
        }
        cursor = 0
        timestamp.mSampleTime = 0
    }

    var rendered = 0
    var renderMs = 0.0
    var writeMs = 0.0
    var peak: Float = 0
    var renderError: OSStatus = noErr
    while rendered < total {
        flags = AudioUnitRenderActionFlags()
        outBuffer.frameLength = frames
        let blockStart = DispatchTime.now()
        let status = unit.renderBlock(&flags, &timestamp, frames, 0,
                                      outBuffer.mutableAudioBufferList, inputBlock)
        renderMs += ms(blockStart, DispatchTime.now())
        if status != noErr {
            renderError = status
            break
        }
        // Peak here rather than from the file afterwards: a caller needs to know
        // a render was silent before it draws a conclusion from it.
        if let channelData = outBuffer.floatChannelData {
            for channel in 0..<Int(format.channelCount) {
                for f in 0..<Int(frames) { peak = max(peak, abs(channelData[channel][f])) }
            }
        }
        timestamp.mSampleTime += Double(frames)
        let writeStart = DispatchTime.now()
        try! file!.write(from: outBuffer)
        writeMs += ms(writeStart, DispatchTime.now())
        rendered += Int(frames)
    }
    // Release it explicitly: this is what patches the RIFF and `data` chunk
    // sizes. Without it the samples are on disk but every reader sees 0 length.
    file = nil

    if renderError != noErr {
        reply(["\"ok\":false", "\"error\":\(quoted("render failed: \(renderError)"))"])
        continue
    }
    let timings = ["state_apply": stateMs, "excitation": excitationMs, "render_block": renderMs,
                   "file_write": writeMs, "total": ms(commandStart, DispatchTime.now())]
        .map { "\(quoted($0.key)):\(String(format: "%.3f", $0.value))" }
        .sorted()
        .joined(separator: ",")
    reply(["\"ok\":true", "\"out\":\(quoted(outPath))",
           "\"peak\":\(String(format: "%.7f", peak))", "\"frames\":\(rendered)", "\"ready_blocks\":\(readyBlocks)",
           // MATCH-ONLY BEGIN (reply)
           "\"tone_sounded\":\(toneSounded)",
           // MATCH-ONLY END
           "\"ms\":{\(timings)}"])
}
