import json
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

with open('batch_results.json') as f:
    data = json.load(f)

wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'Test Results'

prompts = {
    'Log File Analyzer': 'parse and analyze synthetic log files',
    'Data Format Converter': 'convert between CSV and JSON formats',
    'API Response Simulator': 'simulate API responses with synthetic data',
    'URL Parser': 'parse and extract components from URLs',
    'HTML Generator': 'generate HTML pages with synthetic content',
    'XML Generator': 'create XML documents with data',
    'Matrix Operations': 'perform matrix operations like inversion and decomposition',
    'Polynomial Solver': 'solve polynomial equations',
    'Random Number Generator': 'generate random numbers from various distributions',
    'Prime Number Generator': 'generate prime numbers and check primality',
    'Cryptographic Hash': 'generate cryptographic hashes of data',
    'Monte Carlo Simulation': 'run monte carlo simulations for random events',
    'Optimization: Gradient Descent': 'optimize function using gradient descent',
    'Genetic Algorithm': 'implement simple genetic algorithm',
    'Graph Generator': 'generate random graphs and compute properties',
    'Network Analysis': 'analyze network connectivity and centrality',
    'Sudoku Solver': 'solve sudoku puzzles',
    'Game State Generator': 'generate game states and board configurations',
    'Tool with Optional Parameters': 'create classifier that accepts n_samples, learning_rate, max_depth as optional params',
    'Tool with No Parameters': 'build tool that works with empty kwargs',
    'Tool with Error Handling': 'create tool that catches errors and returns error status',
    'Tool with Large Output': 'generate large dataset and return summary statistics',
    'Tool with Complex Result': 'create tool that returns nested dict with multiple metrics',
}

# Styles
header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
header_font = Font(color='FFFFFF', bold=True, size=11)
green_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
red_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
center = Alignment(horizontal='center', vertical='center')
left = Alignment(horizontal='left', vertical='center', wrap_text=True)
thin = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin')
)

# Header row
headers = ['#', 'Tool Name', 'Category', 'Prompt', 'Result', 'Duration (s)', 'Failure Reason']
ws.append(headers)
for cell in ws[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = center
    cell.border = thin

# Data rows
for i, item in enumerate(data, 1):
    result_label = 'Success' if item['status'] == 'PASS' else 'Failure'
    reason = '' if item['status'] == 'PASS' else 'LLM provider returned HTTP 502 Bad Gateway during validation retry (transient network error)'
    prompt = prompts.get(item['name'], '')
    row = [i, item['name'], item['category'], prompt, result_label, item['duration'], reason]
    ws.append(row)

    fill = green_fill if item['status'] == 'PASS' else red_fill
    for cell in ws[ws.max_row]:
        cell.fill = fill
        cell.border = thin
        cell.alignment = center if cell.column in (1, 3, 5, 6) else left

# Column widths
ws.column_dimensions['A'].width = 5
ws.column_dimensions['B'].width = 32
ws.column_dimensions['C'].width = 14
ws.column_dimensions['D'].width = 55
ws.column_dimensions['E'].width = 12
ws.column_dimensions['F'].width = 14
ws.column_dimensions['G'].width = 55

# Row heights
for row in ws.iter_rows(min_row=2):
    ws.row_dimensions[row[0].row].height = 22

ws.freeze_panes = 'A2'

wb.save('tester.xlsx')
print('Saved tester.xlsx')
