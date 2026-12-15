"""Smart Solar Street Light Planner - spacing, panel, battery, payback."""
from dataclasses import dataclass
import math

ROAD_LUX = {"residential_lane": 10, "campus_path": 15, "main_road": 25, "highway": 30}
LED_EFFICACY_LM_PER_W = 140

@dataclass
class StreetLightDesign:
    road_name: str
    road_length_m: float
    road_type: str = "residential_lane"
    pole_height_m: float = 6.0
    hours_per_night: float = 11.0
    autonomy_days: float = 2.0      # cloudy-day backup
    peak_sun_hours: float = 5.0     # typical for much of India
    def required_lux(self): return ROAD_LUX[self.road_type]
    def led_watts(self):
        # area lit per pole approx spacing(3.5x height) x road width(7 m)
        spacing = self.pole_height_m * 3.5
        lumens_needed = self.required_lux() * spacing * 7 / 0.55  # utilisation factor
        watts = lumens_needed / LED_EFFICACY_LM_PER_W
        for standard in (12, 18, 24, 30, 40, 60, 90):
            if watts <= standard: return standard
        return 90
    def spacing_m(self):
        # brighter LED allows wider spacing, capped for uniformity
        return round(min(self.pole_height_m * 4, 18 + self.led_watts() * 0.25), 1)
    def pole_count(self):
        return math.ceil(self.road_length_m / self.spacing_m()) + 1
    def nightly_wh_per_light(self):
        return self.led_watts() * self.hours_per_night
    def panel_watts(self):
        # energy / (sun hours x system efficiency), rounded to standard sizes
        needed = self.nightly_wh_per_light() / (self.peak_sun_hours * 0.75)
        for standard in (40, 60, 80, 100, 120, 150, 200, 250, 330):
            if needed <= standard: return standard
        return 330
    def battery_ah(self, voltage=12.8):  # LiFePO4 pack
        usable_wh = self.nightly_wh_per_light() * self.autonomy_days
        ah = usable_wh / (voltage * 0.85)  # 85% usable depth of discharge
        for standard in (20, 30, 40, 50, 60, 80, 100, 120, 150):
            if ah <= standard: return standard
        return 150
    def cost_per_light_rs(self):
        return round(4500 + self.led_watts() * 90 + self.panel_watts() * 32
                     + self.battery_ah() * 145 + 3500)  # pole+install etc.
    def project_cost_rs(self):
        return self.cost_per_light_rs() * self.pole_count()
    def grid_annual_cost_rs(self, tariff=8.0):
        kwh = self.led_watts() / 1000 * self.hours_per_night * 365 * self.pole_count()
        return round(kwh * tariff + self.pole_count() * 600)  # + maintenance
    def payback_years(self):
        saving = self.grid_annual_cost_rs()
        return round(self.project_cost_rs() / saving, 1) if saving else float("inf")
    def co2_saved_kg_per_year(self, grid_factor=0.82):
        kwh = self.led_watts() / 1000 * self.hours_per_night * 365 * self.pole_count()
        return round(kwh * grid_factor)
    def report(self):
        print(f"\n{self.road_name}: {self.road_length_m} m, {self.road_type} "
              f"({self.required_lux()} lux), pole {self.pole_height_m} m")
        print(f"  LED {self.led_watts()} W | spacing {self.spacing_m()} m | poles {self.pole_count()}")
        print(f"  Nightly energy/light {self.nightly_wh_per_light():.0f} Wh -> "
              f"panel {self.panel_watts()} W, battery {self.battery_ah()} Ah "
              f"({self.autonomy_days} day autonomy)")
        print(f"  Cost/light Rs {self.cost_per_light_rs():,} | project Rs {self.project_cost_rs():,}")
        print(f"  Grid alternative Rs {self.grid_annual_cost_rs():,}/yr -> "
              f"payback ~{self.payback_years()} years")
        print(f"  CO2 avoided ~{self.co2_saved_kg_per_year():,} kg/year")

def main():
    print("=== Smart Solar Street Light Planner ===")
    designs = [
        StreetLightDesign("Village main street", 600, "residential_lane", 6),
        StreetLightDesign("School campus paths", 350, "campus_path", 5),
        StreetLightDesign("Town main road", 1500, "main_road", 8, autonomy_days=3),
        StreetLightDesign("Highway stretch (monsoon, low sun)", 2000, "highway", 9,
                          autonomy_days=3, peak_sun_hours=3.8),
    ]
    for design in designs:
        design.report()
    print("\nNote: size the battery for monsoon autonomy, not the annual average sun.")

if __name__ == "__main__":
    main()
