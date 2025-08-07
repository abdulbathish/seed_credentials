import os
from datetime import datetime
from typing import Dict, Any
import json
from src.utils.app_logger import info, error

class PerformanceReportGenerator:
        
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def save_outputs(self, metrics: Dict, request_types: list, total_rids: int) -> Dict[str, str]:
        """Save metrics and generate consolidated report"""
        try:
            # Create paths
            paths = {
                'report': os.path.join(self.output_dir, 'processing_report.html'),
                'metrics': os.path.join(self.output_dir, 'detailed_metrics.json')
            }
            
            # Save raw metrics
            with open(paths['metrics'], 'w', encoding='utf-8') as f:
                json.dump(metrics, f, indent=2)

            # Generate consolidated HTML report
            html_content = self._generate_consolidated_report(
                metrics=metrics,
                request_types=request_types,
                total_rids=total_rids
            )
            
            with open(paths['report'], 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            return paths
            
        except Exception as e:
            error(f"Error generating report: {e}")
            raise

    def _generate_consolidated_report(self, metrics: Dict, request_types: list, total_rids: int) -> str:        
        total_stats = metrics.get('total_statistics', {})
        api_stats = metrics.get('api_statistics', {})
        
        html_content = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>MOSIP-Credential Request Summary</title>
            <style>
                :root {{
                    --bg-primary: #f4f6f9;
                    --bg-secondary: #ffffff;
                    --text-primary: #1f2937;
                    --text-secondary: #4b5563;
                    --border-color: #e5e7eb;
                    --accent-color: #3b82f6;
                    --success-color: #10b981;
                    --error-color: #ef4444;
                }}
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
                    background-color: var(--bg-primary);
                    color: var(--text-primary);
                    line-height: 1.6;
                }}
                .container {{
                    width: 90%;
                    max-width: 1400px;
                    margin: 2rem auto;
                    background-color: var(--bg-secondary);
                    box-shadow: 0 10px 25px -5px rgba(0,0,0,0.1);
                    border-radius: 12px;
                    overflow: hidden;
                    padding: 2rem;
                }}
                .header {{
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 2rem;
                    padding-bottom: 1rem;
                    border-bottom: 2px solid var(--border-color);
                }}
                .header h1 {{
                    color: var(--accent-color);
                }}
                .metrics-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 1.5rem;
                }}
                .metric-card {{
                    background-color: var(--bg-primary);
                    border-radius: 8px;
                    padding: 1.5rem;
                    border: 1px solid var(--border-color);
                    transition: transform 0.3s ease;
                }}
                .metric-card:hover {{
                    transform: translateY(-5px);
                    box-shadow: 0 5px 15px rgba(0,0,0,0.1);
                }}
                table {{
                    width: 100%;
                    border-collapse: separate;
                    border-spacing: 0;
                }}
                th, td {{
                    padding: 0.75rem;
                    text-align: left;
                    border-bottom: 1px solid var(--border-color);
                }}
                th {{
                    background-color: var(--bg-primary);
                    font-weight: 600;
                    color: var(--text-secondary);
                }}
                .section {{
                    margin-top: 2rem;
                    padding-top: 1rem;
                    border-top: 2px solid var(--border-color);
                }}
                .error-details {{
                    color: var(--error-color);
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Performance Processing Report</h1>
                    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>

                <div class="section">
                    <h2>Overall Processing Statistics</h2>
                    <div class="metrics-grid">
                        <div class="metric-card">
                            <h3>Processing Summary</h3>
                            <table>
                                <tr><td>Total Records</td><td>{total_stats.get('total_records', 0):,}</td></tr>
                                <tr><td>Processed Records</td><td>{total_stats.get('processed_records', 0):,}</td></tr>
                                <tr><td>Successful Records</td><td>{total_stats.get('successful_records', 0):,}</td></tr>
                                <tr><td>Failed Records</td><td>{total_stats.get('failed_records', 0):,}</td></tr>
                                <tr><td>Total Processing Time</td><td>{total_stats.get('total_time', 0):.2f} seconds</td></tr>
                                <tr><td>Processing Rate</td><td>{total_stats.get('records_per_second', 0):.2f} records/sec</td></tr>
                            </table>
                        </div>
                        
                        <div class="metric-card">
                            <h3>API Performance Metrics</h3>
                            <table>
                                <tr><td>Total API Requests</td><td>{api_stats.get('total_requests', 0):,}</td></tr>
                                <tr><td>Successful Requests</td><td>{api_stats.get('successful_requests', 0):,}</td></tr>
                                <tr><td>Failed Requests</td><td>{api_stats.get('failed_requests', 0):,}</td></tr>
                                <tr><td>Request Success Rate</td><td>{api_stats.get('success_rate', 0):.2f}%</td></tr>
                                <tr><td>Mean Response Time</td><td>{api_stats.get('average_response_time', 0):.3f} seconds</td></tr>
                                <tr><td>Total API Retries</td><td>{api_stats.get('retries', 0):,}</td></tr>
                            </table>
                        </div>
                    </div>
                </div>

                <div class="section">
                    <h2>Request Type Breakdown</h2>
                    <div class="table-responsive">
                        <table>
                            <thead>
                                <tr>
                                    <th>Request Type</th>
                                    <th>Total</th>
                                    <th>Success</th>
                                    <th>Failed</th>
                                    <th>Success Rate</th>
                                </tr>
                            </thead>
                            <tbody>
                                {self._generate_request_type_rows(metrics.get('request_metrics', {}))}
                            </tbody>
                        </table>
                    </div>
                </div>

                <div class="section">
                    <h2>Detailed Error Analysis</h2>
                    {self._generate_error_analysis(metrics.get('request_metrics', {}))}
                </div>
            </div>
        </body>
        </html>
        """
        return html_content

    def _generate_request_type_rows(self, request_metrics: Dict) -> str:
        rows = []
        for req_type, stats in request_metrics.items():
            total = stats.get('total', 0)
            success = stats.get('success', 0)
            failed = stats.get('failed', 0)
            success_rate = (success / total * 100) if total > 0 else 0
            
            rows.append(f"""
                <tr>
                    <td>{req_type}</td>
                    <td>{total:,}</td>
                    <td>{success:,}</td>
                    <td>{failed:,}</td>
                    <td>{success_rate:.2f}%</td>
                </tr>
            """)
        return '\n'.join(rows)

    def _generate_error_analysis(self, request_metrics: Dict) -> str:
        sections = []
        
        for req_type, stats in request_metrics.items():
            error_dist = stats.get('error_distribution', {})
            if not error_dist:
                continue
                
            total_errors = sum(error_dist.values())
            error_section = f"""
                <div class="metric-card">
                    <h3>{req_type} Error Breakdown</h3>
                    <div class="error-stats">
                        <p>Total Errors: {total_errors:,} | Unique Error Types: {len(error_dist)}</p>
                    </div>
                    <table>
                        <thead>
                            <tr>
                                <th>Error Description</th>
                                <th>Error Count</th>
                                <th>Error Percentage</th>
                            </tr>
                        </thead>
                        <tbody>
            """
            
            sorted_errors = sorted(error_dist.items(), key=lambda x: x[1], reverse=True)
            
            for error_msg, count in sorted_errors:
                percentage = (count / total_errors * 100) if total_errors > 0 else 0
                error_section += f"""
                    <tr>
                        <td class="error-details">{error_msg}</td>
                        <td>{count:,}</td>
                        <td>{percentage:.2f}%</td>
                    </tr>
                """
            
            error_section += """
                        </tbody>
                    </table>
                </div>
            """
            sections.append(error_section)
        
        return '\n'.join(sections) if sections else "<p>No errors reported during processing.</p>"