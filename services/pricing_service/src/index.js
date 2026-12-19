const grpc = require("@grpc/grpc-js");
const protoLoader = require("@grpc/proto-loader");
const path = require("path");

const PROTO_PATH = path.join(__dirname, "..", "proto", "pricing.proto");
const packageDef = protoLoader.loadSync(PROTO_PATH, { keepCase: true, defaults: true });
const pricingProto = grpc.loadPackageDefinition(packageDef).pricing;

const HOURLY_RATE = 20;
const KWH_RATE = 8;

function calculateFee(call, callback) {
const {minutes, is_ev, kwh } = call.request;
if(minutes < 0 || kwh < 0 ) {
return callback({ code: grpc.status.INVALID_ARGUMENT, message: "Negatif değer olamaz"});
}
const parkingFee = Math.ceil(minutes / 60) * HOURLY_RATE;
const chargingFee = is_ev ? kwh * KWH_RATE :0;
callback(null, {
parking_fee: parkingFee,
charging_fee: chargingFee,
total: parkingFee + chargingFee,
currency: "TRY",
});
}

const server = new grpc.Server();
server.addService(pricingProto.PricingService.service, { CalculateFee: calculateFee });
server.bindAsync("0.0.0.0:50051", grpc.ServerCredentials.createInsecure(), () => {
console.log("pricing-service gRPC 50051 portunda");
});