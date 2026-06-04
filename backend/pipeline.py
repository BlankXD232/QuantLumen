import io
import logging
from typing import Dict, Any, List
import polars as pl

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler()
    ]
)

class FinancialPipeline:
    def __init__(self, volatility_threshold: float = 0.05):
        # Set configuration globally at app startup
        self.threshold = volatility_threshold

    def process_csv(self, source: bytes) -> pl.LazyFrame:
        try:
            # Read raw bytes into memory stream
            df = pl.read_csv(io.BytesIO(source))
            
            # Clean up column spaces and casing
            renamed_df = df.rename({col: col.strip().lower() for col in df.columns})
            
            # Turn into a LazyFrame for optimized processing queries
            lf = renamed_df.lazy()
            
            if "timestamp" in renamed_df.columns:
                lf = lf.upsample(time_column="timestamp", every="1m").forward_fill()
            else:
                lf = lf.forward_fill()
                
            return lf

        except Exception as e:
            logging.error(f"Error processing CSV: {str(e)}")
            return pl.DataFrame().lazy()
    
    def scan_anomalies(self, lf: pl.LazyFrame) -> List[Dict[str, Any]]:
        try:
            if "close" not in lf.schema:
                logging.warning("No 'close' column found in dataset schema")
                return []
            
            # Calculate percent changes on standard closing prices
            analyzed_lf = lf.with_columns(
                ((pl.col("close") - pl.col("close").shift(1)) / pl.col("close").shift(1)).alias("price_pct_change")
            )

            # Filter and pull down the optimized graph output
            anomalies = analyzed_lf.filter(
                pl.col("price_pct_change").abs() > self.threshold
            ).collect()

            return anomalies.to_dicts()
        
        except Exception as e:
            logging.error(f"Error in scan_anomalies: {str(e)}")
            return []
    
    def generate_summary(self, lf: pl.LazyFrame) -> Dict[str, Any]:
        try:
            df = lf.collect()
            return {
                "total_records": df.height,
                "columns_parsed": df.columns,
                "null_count": sum(df.null_count().row(0))
            }
        except Exception as e:
            logging.error(f"Error generating summary: {str(e)}")
            return {}