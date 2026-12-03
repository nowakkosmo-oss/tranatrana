# Fixathon brief – Machine Doctor

## Our track

**Track 2: Reinventing Sustainable Industry** (in collaboration with ABB)
**Chosen alternative: B – Extend the Life of Industrial Equipment**

A more sustainable industrial future means producing what society needs while using less energy, fewer materials and fewer resources. It also means making better use of existing equipment, reducing waste and finding smarter ways to operate complex industrial systems.

AI offers new opportunities to rethink how industries operate, from individual machines and manufacturing processes to entire production systems. **Where can AI make the biggest difference in helping industry become more sustainable?**

### Alternative B: Extend the Life of Industrial Equipment

Industrial components are critical to reliable operations. When they fail unexpectedly, they can cause costly downtime. At the same time, replacing equipment too early can waste materials, resources and valuable operating life. AI can help us better understand how equipment ages, identify early signs of degradation and make more informed maintenance decisions.

**Assignment:** Develop an AI-powered solution that uses sensor or operational data to better understand equipment condition and estimate when maintenance or replacement is actually needed. The track is inspired by ABB's work with condition monitoring, where complex sensor data can help reveal how industrial equipment changes over time.

**Output:** Build a prototype or proof of concept that demonstrates how AI can help extend equipment lifetime and support smarter maintenance decisions. The solution should make its predictions or insights understandable and useful for an operator, rather than simply providing a model score.

**Possible approaches** (inspiration only, own approaches encouraged):

- **Remaining Useful Life:** Estimate how long industrial components can continue operating.
- **Early Warning Systems:** Detect early signs of equipment degradation or abnormal behaviour.
- **Predictive Maintenance:** Help operators determine when maintenance is needed.
- **Equipment Health Monitoring:** Turn complex sensor data into understandable insights about equipment condition.
- **Smarter Replacement Decisions:** Distinguish between equipment that needs attention and equipment that can remain in use.

**About ABB:** A global technology leader in electrification and automation, combining engineering expertise with technology to help industries operate smarter and build a more sustainable future.

## Our idea

Build an MVP for predictive maintenance ("Machine Doctor") using sensor data (such as vibration/temperature from datasets like XJTU-SY Bearing Datasets or NASA Prognostics).

**Problem:** Factories replace components (like bearings or motors) prematurely "just in case", wasting materials, energy and money, or they wait until a breakdown happens. Raw sensor curves and model scores alone are hard for an operator or maintenance technician to turn into practical decisions.

**Solution:** A Streamlit prototype that tracks sensor trends over time, estimates remaining useful life in an understandable way, and turns signals/trends into clear, actionable recommendations for an operator (such as scheduling maintenance during a planned stop instead of replacing a healthy part too early).

## What we need

Explore and analyse time-series sensor data (vibration or temperature) to compare a healthy baseline early on against how patterns shift as wear develops.

1. **Code:** Clean, clear Python that fits the existing repository structure (`app.py` or a new helper module when needed) to load or simulate sensor readings, compute simple health/trend indicators (deviation from baseline, rough remaining margin) and produce a concise summary.
2. **Visualisation:** Show sensor readings and trends clearly (Streamlit/Plotly) so normal operation vs. emerging drift is immediately visible.
3. **Recommendations:** Turn the computed summary into clear, operator-friendly recommendations, without letting an LLM invent sensor numbers or overclaim what a 24-hour prototype can do.

**Goal for the demo:** A working end-to-end flow from sensor data → visual trend → actionable recommendation that we can show in a short live demo.

## Materials

### Suggested starting datasets

**XJTU-SY Bearing Datasets**
Vibration data from bearings tested until failure. Identify degradation patterns and estimate remaining useful life. Start with a small subset of runs.
https://biaowang.tech/xjtu-sy-bearing-datasets/

**Paderborn University – Bearing Data Center**
Vibration and motor current data from healthy and damaged bearings to compare conditions or classify faults.
https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter/data-sets-and-download

### Tips from the organisers

- Plot a vibration feature over one bearing's lifetime to illustrate when degradation becomes visible.
- If estimating remaining useful life, show predictions on a bearing held out of training and report the error or uncertainty.
- A fault classifier and a remaining-life model answer different maintenance questions.
- Lab results need field validation before operational use.

### Optional starter demo

Replay a NASA-simulated engine run and compare the sensor model with an age-only baseline on held-out engines.
https://aelia.se/fixathon/fixathon_engine_maintenance.html

### Additional data sources

- **NASA – Prognostics Center of Excellence Data Repository:** equipment degradation and failure datasets, including bearings, batteries and turbofan engines.
  https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/
- **CORA – IGBT Aging Dataset:** electrical and thermal measurements on degrading power electronics. If access fails, use the DUT1 file link in the data register.
  https://dataverse.csuc.cat/dataset.xhtml?persistentId=doi:10.34810/data3204
- **Zenodo – Run-to-Failure Bearing Dataset:** degradation data from 17 bearings tested until failure under varying speed and load.
  https://zenodo.org/records/10868257

### Data catalogue (local copies)

The catalogue files are downloaded from Google Drive into the repo:

- `data/Fixathon_2026_Data_Source_Register_v03.xlsx` – Excel Data Source Register (tabs: README, Sources, Verified Datasets, Link Validation)
- `data/Fixathon_2026_Verified_Datasets_v03.csv` – CSV Dataset Catalogue (same 47 entries as the Verified Datasets tab)

Match on `source_id` to trace an entry back to its original reference. The Link Validation tab lists tested API requests, alternative access routes and known access issues.

## How to approach the task

1. **Understand the track.** Summarise what the assignment requires, what decisions we can make ourselves, and what data the idea needs. Use the starter demos as inspiration, not as mandatory solutions.
2. **Explore the data catalogue.** Read the README tab in the Excel file, then the Sources (37 references) and Verified Datasets (47 entries) tabs.
3. **Select suitable resources.** Shortlist a few that fit. For each: what it measures, coverage, resolution, access requirements and licence. Assess whether the data supports what we want to demonstrate. Flag any proxy indicators and what they can reasonably tell us.
4. **Retrieve and verify the data.** The Excel/CSV only contain links and metadata; the data comes from the providers. Retrieve a small sample and inspect what is actually returned. Report what was retrieved, what was confirmed from documentation, and what remains uncertain. Do not invent missing data or present synthetic data as real observations.
5. **Develop and test.** Choose the simplest method that can credibly answer the question within 24 hours. Be clear whether inputs are observations, forecasts, simulations or assumptions. Distinguish what the prototype actually demonstrates from what would need further data, validation or development.

**Prioritise a small, working and credible solution over an ambitious but incomplete one.** If a resource is inaccessible, note it and continue with what can be substantiated.
