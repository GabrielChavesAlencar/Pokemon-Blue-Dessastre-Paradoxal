"""Paldea adaptation rules. An inert receipt truth table, never saved or mounted."""
from dataclasses import dataclass
import paldea_cabo_poco as cabo

SPEC="paldea_variant_pair_source.json"
MARKER="MAPID_PALDEA_VERSION_PAIR_SAME_ANCHOR_SOURCE_SCOPE_OK"
SOURCES={"stories":"https://www.pokemon.com/br/videogames-pokemon/pokemon-scarlet-e-pokemon-violet","mounts":"https://press.pokemon.com/en/NEW-DETAILS-REVEALED-FOR-POKEMON-SCARLET-AND-POKEMON-VIOLET-INCLUDING-","way_home":"https://www.serebii.net/scarletviolet/thewayhome.shtml","original_second":"https://www.serebii.net/scarletviolet/legendary.shtml","kitakami":"https://press.pokemon.com/pt-BR/The-Hidden-Treasure-of-Area-Zero-Part-1-The-Teal-Mask-DLC-for-Pokemon-"}
OPPOSITE={"KORAIDON":"MIRAIDON","MIRAIDON":"KORAIDON"}
ARCS=frozenset(("victory_road","path_of_legends","starfall_street"))
ORIGINAL=dict(scarlet_companion="KORAIDON",violet_companion="MIRAIDON",
              three_arcs=["victory_road","path_of_legends","starfall_street"],final_story="the_way_home",
              second_same_species="area_zero_after_the_way_home",kitakami_entry="treasure_hunt_started")
ADAPT=dict(choices=["KORAIDON","MIRAIDON"],one_campaign_choice=True,mount_record="paldea_ride_companion",
           opposite_encounter_record="paldea_opposite_catch",gate="local_league_and_return_to_same_choice_anchor",
           independent_kitakami_receipt="kitakami_only",mount_record_is_not_catch_record=True,
           live_anchor=None,live_species_or_sprite_binding=None,gameplay_activation=False,a04_unchanged=True)


def inspect(spec):
    cabo.need(spec==dict(schema="blue-mapid-paldea-variant-pair-source-contract-v1",
        scope="detached_no_events_no_profile",sources=SOURCES,originals=ORIGINAL,adaptation=ADAPT),
        "unreviewed canon, adaptation, or asset/map activation")


@dataclass(frozen=True)
class ProofFixture:
    """Synthetic inputs: opaque matching anchors, not map IDs or save keys."""
    legend_choice: str | None = None
    mounted_species: str | None = None
    initial_anchor: str | None = None
    physically_returned_to: str | None = None
    native_local_league: bool = False
    other_region_league: bool = False
    arcs: frozenset = frozenset()
    the_way_home_completed: bool = False
    treasure_hunt_started: bool = False
    kitakami_story_receipt: bool = False
    counterpart_previously_caught: bool = False


def evaluate(spec,f):
    inspect(spec)
    cabo.need(isinstance(f,ProofFixture),"test-only fixture required")
    cabo.need(all(type(v) is bool for v in (f.native_local_league,f.other_region_league,
          f.the_way_home_completed,f.treasure_hunt_started,f.kitakami_story_receipt,f.counterpart_previously_caught))
          and isinstance(f.arcs,frozenset),"invalid synthetic receipt types")
    cabo.need(f.legend_choice is None or f.legend_choice in OPPOSITE,"unknown campaign choice")
    cabo.need(f.mounted_species is None or f.mounted_species==f.legend_choice,"mount cannot be rebound by a capture")
    cabo.need(f.arcs<=ARCS and (not f.the_way_home_completed or f.arcs==ARCS),
              "The Way Home cannot replace any core arc")
    cabo.need(not f.kitakami_story_receipt or f.treasure_hunt_started,
              "Kitakami's receipt does not come from the Paldea League")
    cabo.need(f.initial_anchor is None or (isinstance(f.initial_anchor,str) and f.initial_anchor.startswith("synthetic:") and
              len(f.initial_anchor)>len("synthetic:")),"no native anchor or production map ID in this policy fixture")
    cabo.need(f.physically_returned_to is None or (isinstance(f.physically_returned_to,str) and
              f.physically_returned_to.startswith("synthetic:") and len(f.physically_returned_to)>len("synthetic:")),
              "no native map address in a synthetic return")
    cabo.need(f.legend_choice is not None or
              (f.initial_anchor is None and f.mounted_species is None and not f.counterpart_previously_caught),
              "campaign encounter identity missing")
    possible=bool(f.native_local_league and f.legend_choice is not None and f.mounted_species==f.legend_choice and
                  f.initial_anchor is not None and f.physically_returned_to==f.initial_anchor and
                  not f.counterpart_previously_caught)
    return dict(marker=MARKER,synthetic_candidate_only=possible,
        counterpart=OPPOSITE[f.legend_choice] if possible else None,
        companion_unchanged=f.mounted_species,known_paldea_league=f.native_local_league,
        victory_road_complete="victory_road" in f.arcs,
        three_arcs_complete=f.arcs==ARCS,way_home_can_start=f.arcs==ARCS,
        original_area_zero_second_can_be_considered=f.the_way_home_completed,
        kitakami_seal_seen=f.kitakami_story_receipt,
        maps_written=0,saves_written=0,sprites_bound=0,encounters_activated=0,
        storyline_or_campaign_changed=False,a04_unchanged=True)


def local_inputs():
    return cabo.json_read(cabo.HERE/SPEC)
