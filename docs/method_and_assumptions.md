# Assumptions and explanations

## 1. Assumptions

1. **State.** We used Georgia (GA). Any state can be run with `--state XX`.
2. **Years.** "2016 to 2019" and "2020 to 2021" mean calendar years. The data starts in February 2016 and ends in March 2023.
3. **Severity.** In this data, Severity 1 to 4 tells how much an accident slowed traffic. It does not tell how badly people were hurt.
4. **Severity weights.** The brief says severe accidents should count more. We used weights 1, 2, 5 and 10 for Severity 1, 2, 3 and 4.
5. **Double reports.** Two reports with the same start time and the same place (within about 11 m) are one accident. We removed 11,102 double reports.
6. **Sites.** There is no road map in the data. So a site exists only if at least one accident happened there between 2016 and 2023.
7. **Road features.** A site has a signal, stop sign, crossing or junction if at least half of its accidents say so.
8. **Road type.** We read the road type (interstate, highway or local) from the street name. In Georgia, roads GA-401 to GA-421 are interstates with a hidden number (for example, GA-407 is I-285).
9. **Sudden drop.** Some sites had 10 or more accidents a year in 2016 to 2018, then a third or less in 2019. We do not rank them. Either the data was wrong (accidents pinned to one point, then stopped) or the site was already fixed. We found 142 such sites.
10. **Stacked points.** Sometimes 10 or more accidents sit on the exact same GPS point. This is 42% of all accidents, in every year. We kept them, because the place is roughly right. We also ran a side check without them.
11. **Top list.** We pick the top 50 sites, as the brief says.

## 2. No traffic volume: how we handled it

The data does not say how many vehicles use each road. So we cannot measure danger per vehicle.

What we did:

1. We compared each site only with **similar sites**: same road type, same site type, and same kind of area (how many accident sites are within 5 km × 5 km).
2. So "excess accidents" means **more accidents than similar sites**, not "more dangerous per vehicle". A busy road can rank high partly because it is busy.
3. Traffic counts from other data would fix this. We did not add them, because the brief says to use only the named data.

## 3. Task 1: why these distance and grouping rules

**Two kinds of sites:**

- **Intersection:** the accident record says signal, stop sign, give way, roundabout or junction.
- **Road stretch:** every other accident.

**Intersection rule: same 150 m × 150 m square.**

- The Highway Safety Manual counts crashes within 76 m (250 feet) of an intersection as intersection crashes.
- A 150 m square covers about 75 m on each side, and it also covers small GPS errors.
- We do not use the street name, because an intersection has two or more streets.

**Road stretch rule: same street name and same 500 m × 500 m square.**

- Road safety checks usually look at road pieces 160 m to 800 m long.
- 500 m holds enough accidents to compare, and it is short enough for one repair job.
- The street name keeps two roads that run side by side apart.

**Result:** 24,917 sites (4,603 intersections and 20,314 road stretches).

**Limits:** a square's edge can split one intersection into two sites, and a curved road can make a stretch a little longer than 500 m.

## 4. Task 2: Poisson or negative binomial, and why

We built one model for intersections and one for road stretches, using 2016 to 2019 data only.

**What we checked:**

1. **Spread test.** For a Poisson model this number should be close to 1. We got 13.3 for intersections and 22.2 for road stretches. That is far too big.
2. **Zero-accident sites.** Intersections: 1,259 seen, Poisson expects 739, negative binomial expects 1,632. Road stretches: 8,129 seen, Poisson expects 5,434, negative binomial expects 9,751. Poisson is much further off.
3. **AIC (smaller is better).** Intersections: Poisson 39,295, negative binomial 19,833. Road stretches: Poisson 163,651, negative binomial 71,772.
4. **Likelihood-ratio test.** p is less than 0.001 for both, so the negative binomial is clearly better.

**Decision:** negative binomial.

**Why:** sites of the same type still differ in things we cannot see, like traffic, road layout and speed. So accident counts vary much more than a Poisson model allows. The negative binomial has an extra number (alpha) for this extra spread: 1.43 for intersections and 1.99 for road stretches. The Empirical Bayes method needs this number.

## 5. Task 4: how the changes in data sources affect the test

**What changed over the years:**

- The data comes from three sources. How much each source sent changed every year.
- One source stopped in 2022. The data ends in March 2023.
- In 2020, there was less traffic because of COVID.
- So a road can show more or fewer accidents only because of these changes, not because it became safer or more dangerous.

**How this affects the test, and what we did:**

1. **Totals cannot be compared across years.** So we compared each top-50 list's **share** of all accidents in the state, not raw totals.
2. **Expected accidents change with the amount of data.** So we scaled the expected accidents for 2020 to 2021 by how much data there was (a factor of 1.22).
3. **One source may cover some roads better.** So we repeated the test using only the biggest source. The order of the methods stayed the same.
4. **Some sites "vanished" when a source changed how it placed accidents.** So we used the sudden-drop check (assumption 9).
5. **Recent years show the current data best.** We tested this using only years up to 2019 (rank with 2018, check on 2019). The latest year worked best, so we also report a ranking based on recent years.

**Is the test still fair?** Yes. All ranking lists face the same changes, so comparing them with each other is fair. If changes were different in different places, one list could still gain a little. The single-source test and the side check help to show this.
