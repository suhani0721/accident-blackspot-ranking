# Case 3: Which accident blackspots should we fix first?

This project finds the 50 road locations in one US state that most need safety work. It ranks them with the Empirical Bayes method and tests the ranking on later years.

## How to run 

**Step 1: set up the notebook.**

- Create a new Kaggle notebook.
- Click **Add Input** and add the dataset **US Accidents (2016 - 2023)** by Sobhan Moosavi.
- In **Session options**, turn **Internet** on.

**Step 2: run these 4 commands in a notebook cell.**

```bash
!git clone https://github.com/suhani0721/accident-blackspot-ranking.git
%cd accident-blackspot-ranking
!pip install -r requirements.txt
!python run_all.py --data /kaggle/input/us-accidents/US_Accidents_March23.csv --state GA
```

Results are saved in the `outputs` folder.

## Data source

- US Accidents (2016 - 2023) by Sobhan Moosavi, on Kaggle: https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents
- File used: `US_Accidents_March23.csv`
- Only Georgia records are used. No other data is used.

## Tools and AI use

- **Language and libraries:** Python, pandas, numpy, scipy, statsmodels, patsy, matplotlib, folium and tabulate.
- **AI coding assistant:** Claude Code help when errors arose. I reviewed every line, ran it on the real data, and checked the results. 

## Assumptions and written answers

- Assumptions, and the explanations the brief asks for: `docs/method_and_assumptions.md`
- Task 5 written answer: `docs/design_india.md`
