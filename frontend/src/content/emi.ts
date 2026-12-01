export type EmiCalculation = {
  monthlyPayment: number;
  totalRepayment: number;
  totalInterest: number;
};

export function calculateEmi(principal: number, annualRatePercent: number, tenureMonths: number): EmiCalculation | null {
  if (!Number.isFinite(principal) || principal <= 0
    || !Number.isFinite(annualRatePercent) || annualRatePercent < 0
    || !Number.isInteger(tenureMonths) || tenureMonths <= 0) return null;

  const monthlyRate = annualRatePercent / 1200;
  const monthlyPayment = monthlyRate === 0
    ? principal / tenureMonths
    : principal * monthlyRate / (1 - (1 + monthlyRate) ** -tenureMonths);
  if (!Number.isFinite(monthlyPayment)) return null;
  const totalRepayment = monthlyPayment * tenureMonths;
  return {
    monthlyPayment,
    totalRepayment,
    totalInterest: Math.max(0, totalRepayment - principal),
  };
}
