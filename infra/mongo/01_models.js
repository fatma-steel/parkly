const target = db.getSiblingDB("parking_ev");

function applyModel(name, schema) {
  const exists = target.getCollectionNames().includes(name);
  if (exists) {
    target.runCommand({ collMod: name, validator: { $jsonSchema: schema }, validationLevel: "strict", validationAction: "error" });
  } else {
    target.createCollection(name, { validator: { $jsonSchema: schema }, validationLevel: "strict", validationAction: "error" });
  }
  print("model: " + name);
}

applyModel("parking_plans", {
  bsonType: "object",
  required: ["code", "name", "floors", "updated_at"],
  properties: {
    code: { bsonType: "string", pattern: "^[A-Z0-9-]{2,20}$" },
    name: { bsonType: "string", minLength: 2, maxLength: 100 },
    address: { bsonType: "string" },
    floors: {
      bsonType: "array",
      minItems: 1,
      items: {
        bsonType: "object",
        required: ["name", "level", "slots"],
        properties: {
          name: { bsonType: "string" },
          level: { bsonType: "number" },
          slots: {
            bsonType: "array",
            items: {
              bsonType: "object",
              required: ["label", "type", "status"],
              properties: {
                label: { bsonType: "string" },
                type: { enum: ["normal", "charging", "disabled"] },
                status: { enum: ["free", "occupied", "out_of_service"] },
                x: { bsonType: "number" },
                y: { bsonType: "number" },
                rotation: { bsonType: "number" }
              }
            }
          }
        }
      }
    },
    updated_by: { bsonType: "string" },
    updated_at: { bsonType: "date" }
  }
});

applyModel("vehicle_metadata", {
  bsonType: "object",
  required: ["plate", "vehicle_type", "owner", "created_at"],
  properties: {
    plate: { bsonType: "string", pattern: "^[0-9]{2} [A-Z]{1,3} [0-9]{2,4}$" },
    vehicle_type: { enum: ["EV", "HYBRID", "ICE"] },
    brand: { bsonType: "string" },
    model: { bsonType: "string" },
    owner: {
      bsonType: "object",
      required: ["user_id", "full_name"],
      properties: {
        user_id: { bsonType: "string" },
        full_name: { bsonType: "string" },
        phone: { bsonType: "string" }
      }
    },
    battery: {
      bsonType: "object",
      required: ["capacity_kwh", "connector"],
      properties: {
        capacity_kwh: { bsonType: "number", minimum: 1, maximum: 250 },
        connector: { enum: ["Type2", "CCS", "CHAdeMO"] }
      }
    },
    created_at: { bsonType: "date" }
  }
});

applyModel("reservation_history", {
  bsonType: "object",
  required: ["reservation_no", "plate", "slot", "start_at", "end_at", "status", "status_history"],
  properties: {
    reservation_no: { bsonType: "string" },
    plate: { bsonType: "string" },
    slot: {
      bsonType: "object",
      required: ["plan_code", "floor", "label"],
      properties: {
        plan_code: { bsonType: "string" },
        floor: { bsonType: "string" },
        label: { bsonType: "string" }
      }
    },
    start_at: { bsonType: "date" },
    end_at: { bsonType: "date" },
    status: { enum: ["PENDING", "APPROVED", "REVISED", "REJECTED", "COMPLETED"] },
    status_history: {
      bsonType: "array",
      items: {
        bsonType: "object",
        required: ["status", "at"],
        properties: {
          status: { bsonType: "string" },
          at: { bsonType: "date" },
          by: { bsonType: "string" }
        }
      }
    }
  }
});

applyModel("charging_telemetry", {
  bsonType: "object",
  required: ["station_id", "connector_no", "plate", "kwh", "power_kw", "recorded_at"],
  properties: {
    station_id: { bsonType: "string" },
    connector_no: { bsonType: "number", minimum: 1, maximum: 8 },
    plate: { bsonType: "string" },
    kwh: { bsonType: "number", minimum: 0 },
    power_kw: { bsonType: "number", minimum: 0, maximum: 350 },
    recorded_at: { bsonType: "date" }
  }
});

applyModel("charger_health", {
  bsonType: "object",
  required: ["station_id", "status", "temperature_c", "checked_at"],
  properties: {
    station_id: { bsonType: "string" },
    status: { enum: ["OK", "WARNING", "FAULT"] },
    temperature_c: { bsonType: "number", minimum: -40, maximum: 120 },
    error_code: { bsonType: ["string", "null"] },
    checked_at: { bsonType: "date" }
  }
});

target.parking_plans.createIndex({ code: 1 }, { unique: true });
target.vehicle_metadata.createIndex({ plate: 1 }, { unique: true });
target.vehicle_metadata.createIndex({ "owner.user_id": 1 });
target.reservation_history.createIndex({ reservation_no: 1 }, { unique: true });
target.reservation_history.createIndex({ plate: 1, start_at: -1 });
target.reservation_history.createIndex({ "slot.plan_code": 1, "slot.label": 1, start_at: 1 });
target.charging_telemetry.createIndex({ plate: 1, recorded_at: -1 });
target.charger_health.createIndex({ checked_at: 1 }, { expireAfterSeconds: 60 * 60 * 24 * 30 });
target.charger_health.createIndex({ station_id: 1, checked_at: -1 });

print("toplam collection: " + target.getCollectionNames().length);
