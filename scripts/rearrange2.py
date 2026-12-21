from pathlib import Path

file_path = Path('src/Analytics.dc.html')
html = file_path.read_text(encoding='utf-8')

# The current structure has ROW 1, ROW 2, ROW 3, ROW 4
# ROW 1 (Heatmap + Dist)
# ROW 2 (Country + Uncertainty)
# ROW 3 (Pubs + Pillars)
# ROW 4 (Leaderboard)

part1 = html.split('<!-- ROW 1: Heatmap & Distribution -->')[0]
grid1 = html.split('<!-- ROW 1: Heatmap & Distribution -->')[1].split('<!-- ROW 2: Country Comparison & Uncertainty -->')[0]
grid2 = html.split('<!-- ROW 2: Country Comparison & Uncertainty -->')[1].split('<!-- ROW 3: Line Charts (Publications & Pillars) -->')[0]
grid3 = html.split('<!-- ROW 3: Line Charts (Publications & Pillars) -->')[1].split('<!-- ROW 4: Leaderboard -->')[0]
grid4 = html.split('<!-- ROW 4: Leaderboard -->')[1].split('</div>\n\n<footer')[0]
footer = '\n\n<footer' + html.split('</div>\n\n<footer')[1]

heatmap = grid1.split('<!-- Score Distribution Bar Chart -->')[0].replace('<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start">\n    \n', '')
dist = '<!-- Score Distribution Bar Chart -->' + grid1.split('<!-- Score Distribution Bar Chart -->')[1].strip()[:-6] # remove </div> of grid1

country = grid2.split('<!-- Uncertainty Intervals -->')[0].replace('<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start">\n    \n', '')
uncertainty = '<!-- Uncertainty Intervals -->' + grid2.split('<!-- Uncertainty Intervals -->')[1].strip()[:-6] # remove </div> of grid2

pubs_pillars = '<!-- ROW 3: Line Charts (Publications & Pillars) -->' + grid3.strip()[:-6] # remove </div> of grid3

leaderboard = '<!-- ROW 4: Leaderboard -->' + grid4.strip()

# Change the Leaderboard margin-bottom to 0 because we put it in a grid with margin-bottom:60px
leaderboard = leaderboard.replace('margin-bottom:60px', 'margin-bottom:0').replace('<!-- ROW 4: Leaderboard -->', '<!-- Leaderboard -->')

new_layout = f"""  <!-- ROW 1: Heatmap & Country Comparison -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start">
    {heatmap.strip()}

    {country.strip()}
  </div>

  <!-- ROW 2: Line Charts (Publications & Pillars) -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px">
{pubs_pillars.replace('<!-- ROW 3: Line Charts (Publications & Pillars) -->', '').strip()}
  </div>

  <!-- ROW 3: Distribution (Full Width) -->
  {dist.strip()}

  <!-- ROW 4: Uncertainty & Leaderboard -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start; margin-bottom:60px">
    {uncertainty.strip()}

    {leaderboard.strip()}
  </div>
</div>"""

file_path.write_text(part1 + new_layout + footer, encoding='utf-8')
print("Successfully rearranged the layout!")
