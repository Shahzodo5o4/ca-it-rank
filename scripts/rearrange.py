import re
from pathlib import Path

file_path = Path('src/Analytics.dc.html')
html = file_path.read_text(encoding='utf-8')

# We split the HTML around the grid containers.
# There are 4 major sections in the grid area:
# 1. Heatmap
# 2. Distribution
# 3. Country Comparison
# 4. Uncertainty
# 5. Publications & Pillars (they are together in one grid)
# 6. Leaderboard (it is standalone)

heatmap = re.search(r'(<!-- Heatmap Matrix -->.*?</div>)\s*<!-- Score Distribution Bar Chart -->', html, re.DOTALL).group(1)
distribution = re.search(r'(<!-- Score Distribution Bar Chart -->.*?</div>)\s*</div>\s*<!-- ROW 2: Country Comparison & Uncertainty -->', html, re.DOTALL).group(1)
country = re.search(r'(<!-- Country Comparison Strip Plot -->.*?</div>)\s*<!-- Uncertainty Intervals -->', html, re.DOTALL).group(1)
uncertainty = re.search(r'(<!-- Uncertainty Intervals -->.*?</div>)\s*</div>\s*<!-- ROW 3: Line Charts', html, re.DOTALL).group(1)
pubs_pillars = re.search(r'(<!-- ROW 3: Line Charts.*?</div>\s*</div>)\s*<!-- ROW 4: Leaderboard -->', html, re.DOTALL).group(1)
leaderboard = re.search(r'(<!-- ROW 4: Leaderboard -->.*?margin-bottom:60px">.*?</div>)\s*<script>', html, re.DOTALL).group(1)

# Now, we reconstruct the layout section:
# The layout section starts after: <div style="max-width:1280px; margin:40px auto 0; padding:0 20px; display:flex; flex-direction:column; gap:24px">

header_part = html[:html.find('<!-- ROW 1: Heatmap & Distribution -->')]
footer_part = html[html.find('<script>'):]

new_layout = """  <!-- ROW 1: Heatmap & Country Comparison -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start">
    {heatmap}
    {country}
  </div>

  {pubs_pillars}

  <!-- ROW 3: Distribution (Full Width) -->
  {distribution}

  <!-- ROW 4: Uncertainty & Leaderboard -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(500px, 1fr)); gap:24px; align-items:start; margin-bottom:60px">
    {uncertainty}
    {leaderboard}
  </div>
""".format(
    heatmap=heatmap,
    country=country,
    pubs_pillars=pubs_pillars.replace('ROW 3', 'ROW 2'),
    distribution=distribution,
    uncertainty=uncertainty,
    leaderboard=leaderboard.replace('margin-bottom:60px', 'margin-bottom:0').replace('ROW 4: Leaderboard', 'Leaderboard')
)

file_path.write_text(header_part + new_layout + "\n" + footer_part, encoding='utf-8')
print("Successfully rearranged the layout!")
