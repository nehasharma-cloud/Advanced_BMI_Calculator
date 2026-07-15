"""
calculator.py
--------------
Core business-logic module for the Advanced BMI Calculator.

This module intentionally contains NO user-interface code. It is a pure
"model" layer following the MVC-like separation used across the project:

    ui.py        -> View / Controller (Tkinter + ttkbootstrap widgets)
    calculator.py-> Model (all math / health formulas live here)
    database.py  -> Persistence
    charts.py    -> Data visualisation
    pdf_report.py-> Report generation

Keeping the formulas isolated here makes the logic independently unit
testable and reusable (e.g. from a CLI or a future web API) without
touching a single line of UI code.
"""

from dataclasses import dataclass
from enum import Enum


class Gender(Enum):
    """Simple enumeration used for BMR / body-fat formulas."""
    MALE = "Male"
    FEMALE = "Female"


class UnitSystem(Enum):
    """Supported measurement systems."""
    METRIC = "Metric (kg, cm)"
    IMPERIAL = "Imperial (lb, in)"


@dataclass
class BMIResult:
    """
    Immutable container holding every derived health metric produced by
    a single calculation. Passing this single object around the codebase
    (instead of 6-7 loose variables) keeps function signatures clean.
    """
    bmi: float
    category: str
    category_color: str
    health_message: str
    ideal_weight_min: float
    ideal_weight_max: float
    body_fat_percent: float
    bmr: float
    daily_calories: float
    water_intake_liters: float
    protein_grams: float
    weight_kg: float
    height_cm: float


class BMICalculator:
    """
    Encapsulates every health formula used by the application.

    All internal math is performed in METRIC units (kilograms / centimetres).
    Imperial input is converted on the way in so the rest of the class
    never needs to branch on unit system again.
    """

    # BMI category thresholds (WHO standard)
    CATEGORY_TABLE = [
        (0, 18.5, "Underweight", "#3B9EFF"),
        (18.5, 25.0, "Normal", "#2ECC71"),
        (25.0, 30.0, "Overweight", "#F1A208"),
        (30.0, 999.0, "Obesity", "#E74C3C"),
    ]

    HEALTH_MESSAGES = {
        "Underweight": "You are below the healthy weight range. Consider a "
                        "nutrient-rich diet and consult a professional.",
        "Normal": "Great! You have a normal body weight. Keep it up!",
        "Overweight": "You are slightly above the healthy range. Regular "
                       "exercise and a balanced diet can help.",
        "Obesity": "Your BMI indicates obesity. Please consult a healthcare "
                    "professional for a personalised plan.",
    }

    # ---- Unit conversion helpers -----------------------------------
    @staticmethod
    def lb_to_kg(lb: float) -> float:
        return lb * 0.45359237

    @staticmethod
    def in_to_cm(inches: float) -> float:
        return inches * 2.54

    @staticmethod
    def kg_to_lb(kg: float) -> float:
        return kg / 0.45359237

    @staticmethod
    def cm_to_in(cm: float) -> float:
        return cm / 2.54

    # ---- Core calculation --------------------------------------------
    def calculate(self, weight: float, height: float, age: int,
                   gender: Gender, unit_system: UnitSystem) -> BMIResult:
        """
        Run the full calculation pipeline and return a populated
        BMIResult. Raises ValueError on invalid (non-physical) input.
        """
        if weight <= 0 or height <= 0 or age <= 0:
            raise ValueError("Weight, height, and age must be positive numbers.")

        # Normalise everything to metric internally
        if unit_system == UnitSystem.IMPERIAL:
            weight_kg = self.lb_to_kg(weight)
            height_cm = self.in_to_cm(height)
        else:
            weight_kg = weight
            height_cm = height

        height_m = height_cm / 100.0
        bmi = round(weight_kg / (height_m ** 2), 1)

        category, color = self._categorize(bmi)
        message = self.HEALTH_MESSAGES[category]

        ideal_min, ideal_max = self._ideal_weight_range(height_m)
        body_fat = self._estimate_body_fat(bmi, age, gender)
        bmr = self._estimate_bmr(weight_kg, height_cm, age, gender)
        calories = self._daily_calories(bmr)
        water = round(weight_kg * 0.033, 1)          # ~33 ml per kg body weight
        protein = round(weight_kg * 1.6, 1)           # general fitness guideline

        return BMIResult(
            bmi=bmi,
            category=category,
            category_color=color,
            health_message=message,
            ideal_weight_min=ideal_min,
            ideal_weight_max=ideal_max,
            body_fat_percent=body_fat,
            bmr=round(bmr, 0),
            daily_calories=round(calories, 0),
            water_intake_liters=water,
            protein_grams=protein,
            weight_kg=round(weight_kg, 1),
            height_cm=round(height_cm, 1),
        )

    # ---- Public helpers -------------------------------------------------
    def categorize(self, bmi: float):
        """
        Public wrapper around the category lookup so callers outside this
        module (e.g. ui.py) don't need to reach into the "private"
        _categorize() method. Kept as a thin pass-through so existing
        internal call sites are unaffected.
        """
        return self._categorize(bmi)

    # ---- Internal formula helpers -------------------------------------
    def _categorize(self, bmi: float):
        for low, high, name, color in self.CATEGORY_TABLE:
            if low <= bmi < high:
                return name, color
        return "Obesity", "#E74C3C"

    def _ideal_weight_range(self, height_m: float):
        """Healthy-BMI-range (18.5 - 24.9) translated back into kilograms."""
        low = round(18.5 * (height_m ** 2), 1)
        high = round(24.9 * (height_m ** 2), 1)
        return low, high

    def _estimate_bmr(self, weight_kg: float, height_cm: float, age: int,
                       gender: Gender) -> float:
        """Mifflin-St Jeor Equation - the modern standard for BMR estimation."""
        base = (10 * weight_kg) + (6.25 * height_cm) - (5 * age)
        if gender == Gender.MALE:
            return base + 5
        return base - 161

    def _daily_calories(self, bmr: float, activity_factor: float = 1.375) -> float:
        """Default activity factor = 'lightly active' (light exercise 1-3x/week)."""
        return bmr * activity_factor

    def _estimate_body_fat(self, bmi: float, age: int, gender: Gender) -> float:
        """
        Deurenberg formula - estimates body fat % from BMI, age and gender
        without needing skinfold/caliper measurements.
        """
        sex_factor = 1 if gender == Gender.MALE else 0
        body_fat = (1.20 * bmi) + (0.23 * age) - (10.8 * sex_factor) - 5.4
        return round(max(body_fat, 2.0), 1)

    def weight_goal(self, current_weight_kg: float, target_bmi: float,
                     height_cm: float) -> float:
        """Returns the weight (kg) needed to reach a target BMI."""
        height_m = height_cm / 100.0
        target_weight = target_bmi * (height_m ** 2)
        return round(target_weight - current_weight_kg, 1)
