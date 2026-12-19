const dbName = "parking_ev";
const target = db.getSiblingDB(dbName);
[
  "charging_telemetry", "session_logs", "notifications", "audit_logs",
  "incident_media", "user_preferences", "station_photos", "connector_metadata",
  "support_tickets", "report_exports", "parking_events", "billing_events",
  "auth_events", "reservation_history", "charger_health", "payment_webhooks",
  "email_outbox", "sms_outbox", "vehicle_metadata", "rate_limit_events"
].forEach((name) => {
  if (!target.getCollectionNames().includes(name)) target.createCollection(name);
});
target.notifications.createIndex({ user_id: 1, created_at: -1 });
target.charging_telemetry.createIndex({ station_id: 1, recorded_at: -1 });
target.audit_logs.createIndex({ entity_type: 1, entity_id: 1, created_at: -1 });
target.audit_logs.createIndex({ request_id: 1, created_at: -1 });
target.incident_media.createIndex({ entity_type: 1, entity_id: 1, created_at: -1 });
target.session_logs.createIndex({ session_id: 1, created_at: -1 });
