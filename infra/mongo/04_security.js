const target = db.getSiblingDB("parking_ev");

if (target.getCollectionNames().includes("vehicle_owners_masked")) {
  target.vehicle_owners_masked.drop();
}
target.createView("vehicle_owners_masked", "vehicle_metadata", [
  { $project: {
      _id: 0,
      plate: { $concat: [{ $substrCP: ["$plate", 0, 3] }, "*** ", { $substrCP: ["$plate", { $subtract: [{ $strLenCP: "$plate" }, 2] }, 2] }] },
      vehicle_type: 1,
      brand: 1,
      owner_name: { $concat: [{ $substrCP: ["$owner.full_name", 0, 1] }, "***"] },
      owner_phone: { $concat: ["*******", { $substrCP: ["$owner.phone", 7, 4] }] }
  } }
]);
print("maskeli view: vehicle_owners_masked");

function ensureRole(name, privileges, roles) {
  if (target.getRole(name)) {
    target.updateRole(name, { privileges: privileges, roles: roles });
  } else {
    target.createRole({ role: name, privileges: privileges, roles: roles });
  }
  print("rol: " + name);
}

function ensureUser(name, pwd, roles) {
  if (target.getUser(name)) {
    target.updateUser(name, { pwd: pwd, roles: roles });
  } else {
    target.createUser({ user: name, pwd: pwd, roles: roles });
  }
  print("kullanıcı: " + name);
}

ensureRole("parklyAnalyst", [
  { resource: { db: "parking_ev", collection: "vehicle_owners_masked" }, actions: ["find"] },
  { resource: { db: "parking_ev", collection: "charging_telemetry" }, actions: ["find"] },
  { resource: { db: "parking_ev", collection: "charger_health" }, actions: ["find"] }
], []);

ensureRole("parklyOperator", [
  { resource: { db: "parking_ev", collection: "parking_plans" }, actions: ["find", "update"] },
  { resource: { db: "parking_ev", collection: "reservation_history" }, actions: ["find", "insert", "update"] },
  { resource: { db: "parking_ev", collection: "vehicle_metadata" }, actions: ["find"] }
], [{ role: "parklyAnalyst", db: "parking_ev" }]);

ensureRole("parklyAdmin", [], [
  { role: "readWrite", db: "parking_ev" },
  { role: "dbAdmin", db: "parking_ev" },
  { role: "parklyOperator", db: "parking_ev" }
]);

ensureUser("mongo_admin", "Admin123!", [{ role: "parklyAdmin", db: "parking_ev" }]);
ensureUser("mongo_operator", "Operator123!", [{ role: "parklyOperator", db: "parking_ev" }]);
ensureUser("mongo_analyst", "Analyst123!", [{ role: "parklyAnalyst", db: "parking_ev" }]);

print("--- tanımlı kullanıcılar");
printjson(target.getUsers().users.map((u) => ({ user: u.user, roles: u.roles.map((r) => r.role) })));

print("--- analistin gördüğü (maskeli)");
printjson(target.vehicle_owners_masked.find().toArray());
