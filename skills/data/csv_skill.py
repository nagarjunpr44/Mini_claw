"""
CSV data processing skill using pandas.

Provides parsing, querying, and basic statistics for CSV files.
"""

import logging
from pathlib import Path
from typing import Optional

import pandas as pd
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class CSVInput(BaseModel):
    """Input schema for CSV operations."""

    operation: str = Field(
        ..., description="Operation: 'read', 'stats', 'query', 'columns'"
    )
    path: str = Field(..., description="CSV file path (relative to workspace)")
    query: Optional[str] = Field(
        default=None, description="Query expression (for 'query' operation)"
    )
    limit: int = Field(default=10, ge=1, le=100, description="Row limit for results")


class CSVSkill(BaseSkill):
    """
    Process and query CSV files using pandas.

    Supports reading, statistics, querying, and column inspection.
    """

    @property
    def name(self) -> str:
        return "csv_process"

    @property
    def description(self) -> str:
        return "Parse and analyze CSV files. Get statistics, query data, or inspect columns."

    @property
    def category(self) -> str:
        return "data"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return CSVInput

    def _get_csv_path(self, path: str, context: SkillContext) -> Path:
        """Get full path to CSV file."""
        full_path = (context.settings.workspace_dir / path).resolve()

        # Ensure within workspace
        if not str(full_path).startswith(str(context.settings.workspace_dir.resolve())):
            raise ValueError(f"Path '{path}' is outside workspace")

        return full_path

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute CSV operation."""
        operation = params["operation"]
        path = params["path"]
        limit = params.get("limit", 10)

        try:
            csv_path = self._get_csv_path(path, context)

            if not csv_path.exists():
                return {
                    "success": False,
                    "result": None,
                    "error": f"CSV file not found: {path}",
                }

            # Load CSV
            df = pd.read_csv(csv_path)

            if operation == "read":
                # Return first N rows
                preview = df.head(limit)
                result_data = {
                    "path": path,
                    "rows": len(df),
                    "columns": list(df.columns),
                    "preview": preview.to_dict(orient="records"),
                }

                logger.info(f"Read CSV: {path} ({len(df)} rows)")

                return {
                    "success": True,
                    "result": result_data,
                }

            elif operation == "stats":
                # Basic statistics
                stats = df.describe().to_dict()

                # Add info about data types
                dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}

                result_data = {
                    "path": path,
                    "rows": len(df),
                    "columns": list(df.columns),
                    "dtypes": dtypes,
                    "statistics": stats,
                }

                logger.info(f"Generated stats for CSV: {path}")

                return {
                    "success": True,
                    "result": result_data,
                }

            elif operation == "query":
                query_expr = params.get("query")
                if not query_expr:
                    return {
                        "success": False,
                        "result": None,
                        "error": "query is required for query operation",
                    }

                # Execute pandas query
                try:
                    filtered = df.query(query_expr)
                    result_rows = filtered.head(limit)

                    result_data = {
                        "path": path,
                        "query": query_expr,
                        "matched_rows": len(filtered),
                        "result": result_rows.to_dict(orient="records"),
                    }

                    logger.info(f"Queried CSV: {path} ({len(filtered)} matches)")

                    return {
                        "success": True,
                        "result": result_data,
                    }
                except Exception as e:
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Query failed: {e}",
                    }

            elif operation == "columns":
                # Column information
                columns_info = []
                for col in df.columns:
                    col_info = {
                        "name": col,
                        "dtype": str(df[col].dtype),
                        "null_count": int(df[col].isnull().sum()),
                        "unique_count": int(df[col].nunique()),
                    }

                    # Add sample values
                    if df[col].dtype == "object":
                        col_info["sample_values"] = df[col].dropna().head(3).tolist()

                    columns_info.append(col_info)

                result_data = {
                    "path": path,
                    "rows": len(df),
                    "columns": columns_info,
                }

                logger.info(f"Inspected CSV columns: {path}")

                return {
                    "success": True,
                    "result": result_data,
                }

            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Unknown operation: {operation}",
                }

        except ValueError as e:
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
        except Exception as e:
            logger.error(f"CSV operation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
