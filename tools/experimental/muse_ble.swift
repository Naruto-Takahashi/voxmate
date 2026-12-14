import Foundation
import CoreBluetooth
import AppKit

// Line-delimited JSON on stdin/stdout; BLE payloads are base64 encoded.
final class Peripheral: NSObject, CBPeripheralManagerDelegate {
    let serviceID = CBUUID(string: "7fdd3d1c-38ea-46cf-8b46-314ecf5f240c")
    let rxID = CBUUID(string: "4d593029-28a2-4a6e-a1f0-3c2d5e8f9b01")
    let txID = CBUUID(string: "d75dc4ca-7b2b-4e9c-8f0a-1d2e3f4a5b6c")
    let name: String
    var manager: CBPeripheralManager!
    var tx: CBMutableCharacteristic!
    var central: CBCentral?
    var pending: [Data] = []

    init(name: String) {
        self.name = name
        super.init()
        manager = CBPeripheralManager(delegate: self, queue: .main)
    }

    func emit(_ event: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: event),
              let line = String(data: data, encoding: .utf8) else { return }
        print(line); fflush(stdout)
    }

    func peripheralManagerDidUpdateState(_ peripheral: CBPeripheralManager) {
        guard peripheral.state == .poweredOn else {
            if peripheral.state != .unknown && peripheral.state != .resetting {
                emit(["event": "error", "message": "Bluetooth unavailable or permission denied (state \(peripheral.state.rawValue))"])
            }
            return
        }
        let rx = CBMutableCharacteristic(type: rxID, properties: [.write, .writeWithoutResponse], value: nil, permissions: [.writeable])
        tx = CBMutableCharacteristic(type: txID, properties: [.notify, .read], value: nil, permissions: [.readable])
        let service = CBMutableService(type: serviceID, primary: true)
        service.characteristics = [rx, tx]
        peripheral.add(service)
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, didAdd service: CBService, error: Error?) {
        if let error = error { emit(["event": "error", "message": error.localizedDescription]); return }
        // macOS may omit the full discovery name when a 128-bit UUID is advertised.
        // The registered GATT service remains discoverable after connecting.
        peripheral.startAdvertising([CBAdvertisementDataLocalNameKey: name])
    }

    func peripheralManagerDidStartAdvertising(_ peripheral: CBPeripheralManager, error: Error?) {
        if let error = error { emit(["event": "error", "message": error.localizedDescription]) }
        else { emit(["event": "ready", "name": name]) }
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, central: CBCentral, didSubscribeTo characteristic: CBCharacteristic) {
        guard self.central == nil || self.central?.identifier == central.identifier else { return }
        self.central = central
        emit(["event": "subscribe", "mtu": central.maximumUpdateValueLength + 3])
        flush()
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, central: CBCentral, didUnsubscribeFrom characteristic: CBCharacteristic) {
        if self.central?.identifier == central.identifier {
            self.central = nil; pending.removeAll(); emit(["event": "disconnect"])
        }
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, didReceiveWrite requests: [CBATTRequest]) {
        for request in requests {
            guard request.characteristic.uuid == rxID, let value = request.value,
                  central == nil || central?.identifier == request.central.identifier else {
                peripheral.respond(to: request, withResult: .unlikelyError); continue
            }
            peripheral.respond(to: request, withResult: .success)
            emit(["event": "write", "data": value.base64EncodedString()])
        }
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, didReceiveRead request: CBATTRequest) {
        guard request.characteristic.uuid == txID else {
            peripheral.respond(to: request, withResult: .attributeNotFound); return
        }
        request.value = Data()
        peripheral.respond(to: request, withResult: .success)
    }

    func peripheralManagerIsReady(toUpdateSubscribers peripheral: CBPeripheralManager) { flush() }

    func flush() {
        guard let central = central else { return }
        while let value = pending.first {
            guard manager.updateValue(value, for: tx, onSubscribedCentrals: [central]) else { return }
            pending.removeFirst()
            emit(["event": "notified"])
        }
    }

    func command(_ line: String) {
        guard let data = line.data(using: .utf8),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let action = object["action"] as? String else { return }
        if action == "send", let encoded = object["data"] as? String, let packet = Data(base64Encoded: encoded) {
            pending.append(packet); flush()
        } else if action == "disconnect" {
            central = nil; pending.removeAll(); emit(["event": "disconnect"])
        } else if action == "stop" {
            manager.stopAdvertising(); exit(0)
        }
    }
}

guard CommandLine.arguments.count == 2 else { exit(2) }
let app = NSApplication.shared
app.setActivationPolicy(.regular)
app.activate(ignoringOtherApps: true)
let peripheral = Peripheral(name: CommandLine.arguments[1])
DispatchQueue.global().async {
    while let line = readLine() { DispatchQueue.main.async { peripheral.command(line) } }
    DispatchQueue.main.async { peripheral.manager.stopAdvertising(); exit(0) }
}
app.run()
