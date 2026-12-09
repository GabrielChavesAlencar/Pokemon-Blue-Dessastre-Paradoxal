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
        pbMessage(_INTL("O prólogo desta região e a escolha do inicial no mapa ainda não estão disponíveis. " +
                        "A seleção não abriu nem alterou um save."))
        next
      end
"""


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("title source moved or was already staged: " + old.strip())
    return source.replace(old, new, 1)


def render(source, *, android_single_new_game=False):
    if "module BlueKantoTitle" not in source or not all(
        symbol in source for symbol in ("[:blue_test_kanto", "def self.install", "def self.launch_hoenn")
    ):
        raise ValueError("previous shared title does not match")
    if "def self.mapid_request_new_game(region)" in source or "MAPID_ANDROID_SINGLE_NEW_GAME" in source:
        raise ValueError("shared title was already staged")
    labels, choice = LABELS, CHOICE
    if android_single_new_game:
        source = once(source, "module BlueKantoTitle\n",
                      "module BlueKantoTitle\n  MAPID_ANDROID_SINGLE_NEW_GAME = true\n")
        source = once(source, "    indices = (0...commands.length).to_a\n",
                      "    indices = (0...commands.length).to_a\n"
                      "    return indices if MAPID_ANDROID_SINGLE_NEW_GAME\n")
        # The integrated mobile build never falls through to legacy EXE/ZIP launchers,
        # even when a regional readiness proof is missing or invalid.
        labels = once(labels, "if mapid_lab_title? && ",
                      "if (MAPID_ANDROID_SINGLE_NEW_GAME || mapid_lab_title?) && ")
        choice = once(choice, "if mapid_lab_title? && ",
                      "if (MAPID_ANDROID_SINGLE_NEW_GAME || mapid_lab_title?) && ")
        source = once(source, "          return original unless @blue_kanto_quit\n",
                      "          return original unless @blue_kanto_quit || "
                      "BlueKantoTitle::MAPID_ANDROID_SINGLE_NEW_GAME\n")
        source = once(source, "          when :launched then return @blue_kanto_quit\n",
                      "          when :launched\n"
                      "            return @blue_kanto_quit unless BlueKantoTitle::MAPID_ANDROID_SINGLE_NEW_GAME\n")
    source = once(source, "  def self.start_region_names\n", HELPER + "  def self.start_region_names\n")
    source = once(source, "    START_REGIONS.map do |name, region|\n",
                  "    START_REGIONS.map do |name, region|\n" + labels)
    source = once(source, "      region = START_REGIONS[choice][1]\n",
                  "      region = START_REGIONS[choice][1]\n" + choice)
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
