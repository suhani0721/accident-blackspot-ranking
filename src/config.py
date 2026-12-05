DATA_FILE = "data/US_Accidents_March23.csv"
STATE = "GA"
OUTPUT_DIR = "outputs"

FIRST_YEAR = 2016
LAST_YEAR = 2023
BEFORE_YEARS = [2016, 2017, 2018, 2019]
AFTER_YEARS = [2020, 2021]

INTERSECTION_CELL_M = 150
STRETCH_CELL_M = 500
AREA_CELL_M = 5000

SEVERITY_WEIGHTS = {1: 1, 2: 2, 3: 5, 4: 10}

STACK_DECIMALS = 5
STACK_LIMIT = 10

RECENT_YEARS = [2019]
VALIDATION_WINDOWS = [[2016, 2017, 2018], [2017, 2018], [2018]]
VALIDATION_YEAR = 2019

HIDDEN_INTERSTATES = {"GA": [401, 421]}

DROP_EARLY_YEARS = [2016, 2017, 2018]
DROP_CHECK_YEAR = 2019
DROP_MIN_EARLY_MEAN = 10
DROP_RATIO = 0.33

TOP_N = 50

COLUMNS = [
    "ID",
    "Source",
    "Severity",
    "Start_Time",
    "Start_Lat",
    "Start_Lng",
    "Street",
    "City",
    "County",
    "State",
    "Weather_Condition",
    "Sunrise_Sunset",
    "Junction",
    "Traffic_Signal",
    "Stop",
    "Crossing",
    "Give_Way",
    "Roundabout",
    "Railway",
    "Station",
    "Amenity",
    "Bump",
    "Traffic_Calming",
]

FLAGS = [
    "Junction",
    "Traffic_Signal",
    "Stop",
    "Crossing",
    "Give_Way",
    "Roundabout",
    "Railway",
    "Station",
    "Amenity",
    "Bump",
    "Traffic_Calming",
]
