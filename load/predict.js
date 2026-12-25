// Load test: k6 run load/predict.js
// VUS (concurrent clients) and DURATION can be set with -e, for example -e VUS=50.
import { check } from "k6";
import http from "k6/http";

const url = __ENV.URL || "http://mlp.localhost:8081";
const host = __ENV.HOST_HEADER; // for running where mlp.localhost does not resolve

export const options = {
  vus: Number(__ENV.VUS || 20),
  duration: __ENV.DURATION || "60s",
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<500"],
  },
};

// One malignant and one benign sample from the dataset, in its column order.
const data = open("../data/data.csv").trim().split("\n").map((line) => line.trim().split(","));
const statistics = ["mean", "se", "worst"];
const measurements = [
  "radius", "texture", "perimeter", "area", "smoothness",
  "compactness", "concavity", "concave_points", "symmetry", "fractal_dimension",
];
const names = statistics.flatMap((s) => measurements.map((m) => `${m}_${s}`));
const bodies = ["M", "B"].map((diagnosis) => {
  const row = data.find((columns) => columns[1] === diagnosis);
  return JSON.stringify(Object.fromEntries(names.map((n, i) => [n, Number(row[i + 2])])));
});

export default function () {
  const headers = { "Content-Type": "application/json" };
  if (host) headers.Host = host;
  const response = http.post(`${url}/v1/predict`, bodies[__ITER % 2], { headers });
  check(response, { "status is 200": (r) => r.status === 200 });
}
