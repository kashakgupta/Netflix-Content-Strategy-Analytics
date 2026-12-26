# Data and third-party notices

## Catalogue

The [Netflix Movies and TV Shows dataset by Shivam Bansal](https://www.kaggle.com/datasets/shivamb/netflix-shows) lists [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) on its data card. The five CSVs under `data/processed` were derived from the 8,807-entry historical snapshot using [the cleaning notebook](notebooks/02_Data_Cleaning.ipynb). The [cleaning report](reports/phase3_cleaning.md) describes the transformations. The original CSV and private PostgreSQL exports stay outside the repository.

The source declaration applies to the dataset as offered by its contributor. It provides no endorsement or rights to third-party trademarks. Netflix is named to identify the subject of this independent educational analysis. The project has no affiliation with Netflix.

## Maps and interactive charts

The dashboard uses [Plotly's world boundary file](https://github.com/plotly/plotly.js/blob/master/dist/topojson/world_50m.json) from the [Plotly distribution](https://cdn.plot.ly/world_50m.json) to display geographic data offline. Made with [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/). The map retains the geography supplied by the boundary data. See the [coverage table](results/tables/phase4/map_coverage.csv) for unmapped historical labels.

The interactive HTML exports include Plotly.js. See [Plotly.js licensing](https://github.com/plotly/plotly.js/blob/master/LICENSE) and the notices bundled in those files. The following MIT notice covers Plotly components only. It does not license the project's original code.

- Plotly.js © 2012–2026, Plotly, Inc.
- © 2016–2024 Plotly Technologies Inc. (Plotly.js repository)


MIT License

Copyright (c) 2016-2026 Plotly Technologies Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
