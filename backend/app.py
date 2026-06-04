from fastapi import FastAPI, UploadFile, File, HTTPException
from backend.pipeline import FinancialPipeline
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI(
    title="QuantLumen API Engine",
    description="High-performance backend utility for financial data cleaning and anomaly insights.",
    version="1.0.0"
)

# Initializes smoothly with global threshold logic
pipeline = FinancialPipeline(volatility_threshold=0.05)

class AnalysisResponse(BaseModel):
    summary: Dict[str, Any]
    anomalies: list
    recommendations: list

@app.post("/api/v1/analyze", response_model=AnalysisResponse)
async def analyze_financial_file(file: UploadFile = File(...)):
    """
    Accepts raw broker CSV files, streams them into the Polars pipeline,
    and returns a structured JSON evaluation sheet.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file type. Only CSV files are processed.")

    try:
        contents = await file.read()
        
        # Trigger the Polars lazy processing pipeline
        lazy_df = pipeline.process_csv(contents)
        
        # Resolve metrics and extract lists from execution graph
        summary = pipeline.generate_summary(lazy_df)
        anomalies = pipeline.scan_anomalies(lazy_df)
        
        # Generate algorithmic structural insights
        recommendations = []
        if len(anomalies) > 0:
            recommendations.append(
                f"High volatility data points detected ({len(anomalies)} instances). Inspect key transaction times."
            )
        else:
            recommendations.append(
                "Data profile displays structural baseline consistency. No manual adjustments needed."
            )

        return {
            "summary": summary,
            "anomalies": anomalies,
            "recommendations": recommendations
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data pipeline failure: {str(e)}")