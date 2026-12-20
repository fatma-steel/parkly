const target = db.getSiblingDB("parking_ev");

print("--- istasyon bazında şarj özeti");
printjson(target.charging_telemetry.aggregate([
  { $group: { _id: "$station_id", toplam_kwh: { $sum: "$kwh" }, ort_guc_kw: { $avg: "$power_kw" }, olcum: { $sum: 1 } } },
  { $project: { _id: 0, istasyon: "$_id", toplam_kwh: 1, ort_guc_kw: { $round: ["$ort_guc_kw", 1] }, olcum: 1 } },
  { $sort: { toplam_kwh: -1 } }
]).toArray());

print("--- kat bazında doluluk");
printjson(target.parking_plans.aggregate([
  { $unwind: "$floors" },
  { $unwind: "$floors.slots" },
  { $group: {
      _id: { otopark: "$name", kat: "$floors.name" },
      toplam: { $sum: 1 },
      dolu: { $sum: { $cond: [{ $eq: ["$floors.slots.status", "occupied"] }, 1, 0] } },
      sarjli: { $sum: { $cond: [{ $eq: ["$floors.slots.type", "charging"] }, 1, 0] } }
  } },
  { $project: { _id: 0, otopark: "$_id.otopark", kat: "$_id.kat", toplam: 1, dolu: 1, sarjli: 1,
      doluluk_yuzde: { $round: [{ $multiply: [{ $divide: ["$dolu", "$toplam"] }, 100] }, 0] } } },
  { $sort: { kat: 1 } }
]).toArray());

print("--- rezervasyon + araç sahibi ($lookup)");
printjson(target.reservation_history.aggregate([
  { $lookup: { from: "vehicle_metadata", localField: "plate", foreignField: "plate", as: "arac" } },
  { $unwind: { path: "$arac", preserveNullAndEmptyArrays: true } },
  { $project: { _id: 0, reservation_no: 1, plate: 1, yer: { $concat: ["$slot.floor", " / ", "$slot.label"] }, status: 1,
      sahip: { $ifNull: ["$arac.owner.full_name", "kayıt yok"] }, durum_sayisi: { $size: "$status_history" } } }
]).toArray());

print("--- UDF: $function ile ücret hesabı");
printjson(target.reservation_history.aggregate([
  { $lookup: { from: "vehicle_metadata", localField: "plate", foreignField: "plate", as: "arac" } },
  { $lookup: { from: "charging_telemetry", localField: "plate", foreignField: "plate", as: "sarj" } },
  { $project: {
      _id: 0, reservation_no: 1, plate: 1,
      dakika: { $divide: [{ $subtract: ["$end_at", "$start_at"] }, 60000] },
      ev: { $eq: [{ $first: "$arac.vehicle_type" }, "EV"] },
      kwh: { $sum: "$sarj.kwh" }
  } },
  { $addFields: {
      ucret: { $function: {
        body: function (dakika, ev, kwh) {
          const park = Math.ceil(dakika / 60) * 20;
          const sarj = ev ? kwh * 8 : 0;
          return { park: park, sarj: sarj, toplam: park + sarj, kdv_dahil: Math.round((park + sarj) * 1.2 * 100) / 100 };
        },
        args: ["$dakika", "$ev", "$kwh"],
        lang: "js"
      } }
  } }
]).toArray());

print("--- arızalı istasyonlar");
printjson(target.charger_health.aggregate([
  { $match: { status: { $in: ["WARNING", "FAULT"] } } },
  { $lookup: { from: "charging_telemetry", localField: "station_id", foreignField: "station_id", as: "olcumler" } },
  { $project: { _id: 0, station_id: 1, status: 1, temperature_c: 1, error_code: 1, son_24s_kwh: { $sum: "$olcumler.kwh" } } }
]).toArray());

print("--- performans: plaka araması index kullanıyor mu");
const plan = target.vehicle_metadata.find({ plate: "45 ABC 123" }).explain("executionStats");
const winning = plan.queryPlanner.winningPlan.queryPlan || plan.queryPlanner.winningPlan;
const scan = winning.inputStage || winning;
printjson({
  asama: scan.stage,
  index: scan.indexName || null,
  taranan_belge: plan.executionStats.totalDocsExamined,
  donen_belge: plan.executionStats.nReturned
});
