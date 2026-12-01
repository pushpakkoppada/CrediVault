import { createWorker, OEM, PSM } from "tesseract.js";

const documentMarkers = [
  { type: "Aadhaar card", pattern: /\baadhaa?r\b|\buidai\b|unique identification authority|आधार/i },
  { type: "PAN card", pattern: /permanent account (number|no\.?)|income\s*tax department|\bpan card\b/i },
  { type: "Voter ID card", pattern: /election commission of india|elector(?:s|['’]s)? photo identity card|\bvoter id\b/i },
  { type: "Driving licence", pattern: /driv(?:ing|er['’]?s) licen[cs]e|motor driving licen[cs]e/i },
  { type: "Passport", pattern: /\bpassport (?:number|no\.?|type)\b|republic of india[\s\S]{0,70}\bpassport\b|\bpassport\b[\s\S]{0,70}republic of india/i },
  { type: "Bank statement", pattern: /statement of account|\bbank statement\b/i },
  { type: "Salary slip", pattern: /\bsalary slip\b|\bpay\s*slip\b/i },
];

export function identifyDocumentText(text: string): string | null {
  const normalized = text.replace(/\s+/g, " ");
  const matches = documentMarkers.filter(item => item.pattern.test(normalized));
  return matches.length === 1 ? matches[0].type : null;
}

export async function identifyDocumentImage(file: File): Promise<string | null> {
  const assets = new URL("./ocr/", window.location.href);
  let worker: Awaited<ReturnType<typeof createWorker>> | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const identify = async () => {
    worker = await createWorker("eng", OEM.LSTM_ONLY, {
      workerPath: new URL("worker.min.js", assets).href,
      corePath: new URL("tesseract-core-lstm.wasm.js", assets).href,
      langPath: assets.href,
      workerBlobURL: false,
      cacheMethod: "none",
      errorHandler: () => {},
    });
    await worker.setParameters({ tessedit_pageseg_mode: PSM.SPARSE_TEXT });
    const { data } = await worker.recognize(file);
    return identifyDocumentText(data.text);
  };
  let timedOut = false;
  const deadline = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      timedOut = true;
      reject(new Error("Document recognition timed out."));
    }, 45000);
  });
  const result = identify();
  try {
    return await Promise.race([result, deadline]);
  } finally {
    clearTimeout(timer);
    if (worker) await worker.terminate();
    else if (timedOut) void result.finally(() => worker?.terminate()).catch(() => {});
  }
}
