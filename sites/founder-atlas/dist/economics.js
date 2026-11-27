export function economics({price,variableCost,churn,cpc,clickToTrial,trialToPaid,paybackMonths}) {
  const values=[price,variableCost,churn,cpc,clickToTrial,trialToPaid,paybackMonths];
  if(values.some(v=>!Number.isFinite(v))||price<=0||variableCost<0||variableCost>price||churn<=0||churn>100||cpc<0||clickToTrial<=0||clickToTrial>100||trialToPaid<=0||trialToPaid>100||paybackMonths<=0||paybackMonths>120) return {error:'Enter valid assumptions. Price and conversion rates must be positive; variable cost cannot exceed price. Churn must be above zero.'};
  const contribution=price-variableCost, monthlyChurn=churn/100, conversion=clickToTrial/100*trialToPaid/100;
  const cac=cpc/conversion;
  // Cohort contribution assumes first payment now, then monthly independent churn.
  const contributionWithinPayback=contribution*(1-Math.pow(1-monthlyChurn,paybackMonths))/monthlyChurn;
  const contributionLtv=contribution/monthlyChurn;
  return {contribution,conversion,cac,contributionLtv,contributionWithinPayback,maxCpc:contributionWithinPayback*conversion,headroom:contributionWithinPayback-cac};
}
