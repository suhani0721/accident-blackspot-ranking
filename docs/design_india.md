# Task 5: an Indian state highway

The brief asks: accidents are recorded by chainage (not GPS), and traffic is counted only at toll plazas. What would we change?

## 1. Change 1: use chainage instead of GPS

**Make sites from chainage.**

- A highway is one long line. So a place is just "highway number + chainage". We do not need squares.
- **Road stretches:** cut the highway into 500 m pieces (0+000 to 0+500, 0+500 to 1+000, and so on).
- **Sliding pieces:** also check 500 m pieces that move forward 100 m at a time. Then a blackspot that sits on the edge of two pieces is not split in half.
- **Special spots:** junctions, bridges, sharp curves, toll plazas and village entries become their own sites (100 m on each side). We take their chainage from the road's strip plan. They play the role of "intersections".

**Clean the chainage first.**

- Police reports often say "near X village" or round to the nearest km. We turn village names into chainage using the strip plan, and mark these accidents as "rough".
- When the road is changed (new bypass or straightened curve), the chainage changes. We keep a list of old and new chainage.
- We also note which side of the road the accident was on.

## 2. Change 2: use toll plaza counts for traffic

**Spread the toll counts along the road.**

- A toll plaza counts vehicles at one point. Between two plazas, we assume the same number of vehicles per day.
- At big junctions, traffic changes. We check these with short hand counts (for example, 7 days at 3 or 4 junctions).
- Toll data also tells the **type of vehicle** (trucks, cars, buses). We use the share of trucks as extra information in the model.

**This makes the model better than the US one.** In the US data we had no traffic numbers. Here, each stretch gets a traffic number, so we can compare accidents **per vehicle**, not only per site.

## 3. Other changes to the method

- **Build the model again on Indian data.** A model built on US roads does not fit Indian roads. If there are too few Indian sites, we start from the Highway Safety Manual model and adjust it with one number: (accidents seen) ÷ (accidents the model expected).
- **Use Indian severity.** Indian records say fatal, grievous injury, minor injury or damage only. Deaths should count the most, because saving lives is the main goal.
- **Rank on serious accidents.** Minor accidents are often not reported in India, so ranking on fatal and grievous accidents is more reliable.
- **Test it the same way.** Rank using the first 3 years, then check on the next 2 years, and compare with the raw count.

## 4. Limits

- A wrong chainage puts an accident in the wrong piece. We report how many accidents have rough chainage.
- Toll plazas miss short local trips between them, so traffic on some stretches is only an estimate.
