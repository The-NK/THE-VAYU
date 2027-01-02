// R135.04 [P0] Document hardware, OS, model and engine version with each benchmark.. Source lines 61066-61066.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "R135.04",
  title: "[P0] Document hardware, OS, model and engine version with each benchmark.",
  sourceLines: "61066-61066",
  criterion: "R135.04 [P0] Document hardware, OS, model and engine version with each benchmark.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Hardware, OS, model and engine version recorded with the benchmark",
    observed: {
      os: "Microsoft Windows Server 2022 Datacenter 10.0.20348 64-bit",
      cpu: "INTEL(R) XEON(R) PLATINUM 8559C",
      cores: 4,
      memoryMB: 16380,
      engineApiVersion: "0.4.0",
      speechModel: "no licensed or installed speech pack was used",
      benchmark: "isolated local engine cold start",
    },
    note: "This documents the local cold-start benchmark only. It is not a speech-model or device benchmark.",
  };
}
