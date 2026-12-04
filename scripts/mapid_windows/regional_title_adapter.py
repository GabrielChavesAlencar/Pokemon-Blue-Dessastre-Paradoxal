"""Render the lab-only New Game choices without using old standalone ZIP gates."""
from pathlib import Path

REGIONS = {"johto": "Johto", "hoenn": "Hoenn", "sinnoh": "Sinnoh"}

HELPER = """  def self.mapid_lab_title?
    defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:lab_johto_points) &&
      BlueRegionTravel.respond_to?(:lab_hoenn_points) &&
      BlueRegionTravel.respond_to?(:sinnoh_points) &&
      BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed?
  rescue StandardError
    false
  end

  def self.mapid_new_game_ready?(region)
    return false unless mapid_lab_title? && [:johto, :hoenn, :sinnoh].include?(region)
    return false unless defined?(BlueMapIDLabRegionalStart) &&
      BlueMapIDLabRegionalStart.respond_to?(:available?) &&
      BlueMapIDLabRegionalStart.respond_to?(:request_initial)
    BlueMapIDLabRegionalStart.available?(region.to_s.upcase) == true
  rescue StandardError
    false
  end

  def self.mapid_request_new_game(region)
    return false unless mapid_new_game_ready?(region)
    BlueMapIDLabRegionalStart.request_initial(region.to_s.upcase) == true
  rescue StandardError
    false
  end

"""

LABELS = """      if mapid_lab_title? && [:johto, :hoenn, :sinnoh].include?(region)
        title = {johto: "Johto", hoenn: "Hoenn", sinnoh: "Sinnoh"}.fetch(region)
        next _INTL(mapid_new_game_ready?(region) ? title : title + " (início direto em preparação)")
      end
"""

CHOICE = """      if mapid_lab_title? && [:johto, :hoenn, :sinnoh].include?(region)
        return :integrated if mapid_request_new_game(region)
        pbMessage(_INTL("O início direto nesta região ainda não foi validado no MapID Lab. " +
                        "Se já tiver um Pokémon, use o agente regional para viajar. Nenhum save foi alterado."))
        next
      end
"""


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("title source moved or was already staged: " + old.strip())
    return source.replace(old, new, 1)


def render(source):
    if "module BlueKantoTitle" not in source or not all(
        symbol in source for symbol in ("[:blue_test_kanto", "def self.install", "def self.launch_hoenn")
    ):
        raise ValueError("previous shared title does not match")
    source = once(source, "  def self.start_region_names\n", HELPER + "  def self.start_region_names\n")
    source = once(source, "    START_REGIONS.map do |name, region|\n",
                  "    START_REGIONS.map do |name, region|\n" + LABELS)
    source = once(source, "      region = START_REGIONS[choice][1]\n",
                  "      region = START_REGIONS[choice][1]\n" + CHOICE)
    return source


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        raise SystemExit("usage: regional_title_adapter.py SOURCE DETACHED_DESTINATION")
    source, output = map(Path, sys.argv[1:])
    if source.resolve() == output.resolve() or output.exists() or output.is_symlink():
        raise SystemExit("refuse overwriting title or candidate")
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(render(source.read_text(encoding="utf-8-sig")))
