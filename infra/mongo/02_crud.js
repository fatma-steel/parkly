const target = db.getSiblingDB("parking_ev");
const now = new Date();
const hour = 60 * 60 * 1000;

["parking_plans", "vehicle_metadata", "reservation_history", "charging_telemetry", "charger_health"].forEach((name) => {
  target[name].deleteMany({});
});

target.parking_plans.insertOne({
  code: "MERKEZ",
  name: "Merkez Otopark",
  address: "Turgutlu, Manisa",
  floors: [
    {
      name: "Kat 1",
      level: 0,
      slots: [
        { label: "A1", type: "normal", status: "free", x: 260, y: 220 },
        { label: "A2", type: "charging", status: "occupied", x: 350, y: 220 },
        { label: "A3", type: "normal", status: "occupied", x: 440, y: 220 },
        { label: "A4", type: "disabled", status: "free", x: 530, y: 220 }
      ]
    },
    {
      name: "Kat -1",
      level: -1,
      slots: [
        { label: "B1", type: "charging", status: "free", x: 260, y: 220 },
        { label: "B2", type: "charging", status: "occupied", x: 350, y: 220 },
        { label: "B3", type: "normal", status: "out_of_service", x: 440, y: 220 }
      ]
    }
  ],
  updated_by: "admin@example.com",
  updated_at: now
});

target.vehicle_metadata.insertMany([
  { plate: "45 ABC 123", vehicle_type: "EV", brand: "Togg", model: "T10X", owner: { user_id: "u-1", full_name: "Ayşe Yılmaz", phone: "05321234567" }, battery: { capacity_kwh: 88.5, connector: "CCS" }, created_at: now },
  { plate: "35 KLM 456", vehicle_type: "EV", brand: "Tesla", model: "Model Y", owner: { user_id: "u-2", full_name: "Mehmet Demir", phone: "05439876543" }, battery: { capacity_kwh: 75, connector: "Type2" }, created_at: now },
  { plate: "07 FT 2026", vehicle_type: "HYBRID", brand: "Toyota", model: "C-HR", owner: { user_id: "u-3", full_name: "Zeynep Kaya", phone: "05051112233" }, battery: { capacity_kwh: 4.1, connector: "Type2" }, created_at: now },
  { plate: "16 PR 789", vehicle_type: "ICE", brand: "Renault", model: "Clio", owner: { user_id: "u-1", full_name: "Ayşe Yılmaz", phone: "05321234567" }, created_at: now }
]);

target.reservation_history.insertMany([
  { reservation_no: "RZ-1001", plate: "45 ABC 123", slot: { plan_code: "MERKEZ", floor: "Kat 1", label: "A2" }, start_at: new Date(now.getTime() - 3 * hour), end_at: new Date(now.getTime() - 1 * hour), status: "COMPLETED", status_history: [{ status: "PENDING", at: new Date(now.getTime() - 26 * hour), by: "u-1" }, { status: "APPROVED", at: new Date(now.getTime() - 25 * hour), by: "admin" }, { status: "COMPLETED", at: new Date(now.getTime() - 1 * hour), by: "system" }] },
  { reservation_no: "RZ-1002", plate: "35 KLM 456", slot: { plan_code: "MERKEZ", floor: "Kat -1", label: "B2" }, start_at: new Date(now.getTime() + 1 * hour), end_at: new Date(now.getTime() + 3 * hour), status: "APPROVED", status_history: [{ status: "PENDING", at: new Date(now.getTime() - 5 * hour), by: "u-2" }, { status: "APPROVED", at: new Date(now.getTime() - 4 * hour), by: "admin" }] },
  { reservation_no: "RZ-1003", plate: "07 FT 2026", slot: { plan_code: "MERKEZ", floor: "Kat 1", label: "A3" }, start_at: new Date(now.getTime() + 2 * hour), end_at: new Date(now.getTime() + 4 * hour), status: "REVISED", status_history: [{ status: "PENDING", at: new Date(now.getTime() - 3 * hour), by: "u-3" }, { status: "REVISED", at: new Date(now.getTime() - 2 * hour), by: "admin" }] },
  { reservation_no: "RZ-1004", plate: "16 PR 789", slot: { plan_code: "MERKEZ", floor: "Kat 1", label: "A1" }, start_at: new Date(now.getTime() + 5 * hour), end_at: new Date(now.getTime() + 6 * hour), status: "PENDING", status_history: [{ status: "PENDING", at: now, by: "u-1" }] }
]);

const telemetry = [];
["ST-1", "ST-2", "ST-3"].forEach((station, s) => {
  for (let i = 0; i < 6; i++) {
    telemetry.push({
      station_id: station,
      connector_no: (i % 2) + 1,
      plate: i % 2 === 0 ? "45 ABC 123" : "35 KLM 456",
      kwh: 4 + s * 2 + i,
      power_kw: [22, 50, 150][s] - i,
      recorded_at: new Date(now.getTime() - (i + 1) * hour)
    });
  }
});
target.charging_telemetry.insertMany(telemetry);

target.charger_health.insertMany([
  { station_id: "ST-1", status: "OK", temperature_c: 31, error_code: null, checked_at: now },
  { station_id: "ST-2", status: "WARNING", temperature_c: 68, error_code: "TEMP_HIGH", checked_at: now },
  { station_id: "ST-3", status: "FAULT", temperature_c: 95, error_code: "CONNECTOR_LOCK", checked_at: now }
]);

print("--- READ: EV araçlar");
printjson(target.vehicle_metadata.find({ vehicle_type: "EV" }, { _id: 0, plate: 1, "owner.full_name": 1, "battery.capacity_kwh": 1 }).toArray());

print("--- READ: Kat 1'deki boş yerler");
printjson(target.parking_plans.aggregate([
  { $unwind: "$floors" },
  { $match: { "floors.name": "Kat 1" } },
  { $project: { _id: 0, floor: "$floors.name", free: { $filter: { input: "$floors.slots", as: "s", cond: { $eq: ["$$s.status", "free"] } } } } }
]).toArray());

print("--- UPDATE: RZ-1004 onaylandı");
target.reservation_history.updateOne(
  { reservation_no: "RZ-1004" },
  { $set: { status: "APPROVED" }, $push: { status_history: { status: "APPROVED", at: new Date(), by: "admin" } } }
);
printjson(target.reservation_history.findOne({ reservation_no: "RZ-1004" }, { _id: 0, status: 1, status_history: 1 }));

print("--- UPDATE: A1 park yeri dolu yapıldı");
target.parking_plans.updateOne(
  { code: "MERKEZ" },
  { $set: { "floors.$[f].slots.$[s].status": "occupied", updated_at: new Date() } },
  { arrayFilters: [{ "f.name": "Kat 1" }, { "s.label": "A1" }] }
);

print("--- DELETE: 16 PR 789 silindi");
printjson(target.vehicle_metadata.deleteOne({ plate: "16 PR 789" }));

print("--- VALIDATION: hatalı plaka reddedilmeli");
try {
  target.vehicle_metadata.insertOne({ plate: "hatali", vehicle_type: "EV", owner: { user_id: "x", full_name: "Test" }, created_at: new Date() });
  print("HATA: kayıt eklendi");
} catch (e) {
  print("reddedildi: " + e.message.split("\n")[0]);
}
