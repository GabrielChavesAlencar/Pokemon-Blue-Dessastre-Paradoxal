# Detached compile admission probe; no mutations, title hooks or saved data.
# Keep the Windows mount's original 20-edge check intact.
module BlueMapIDKalosR04Admission
  def self.need(ok, message)
    raise message unless ok
  end

  def self.verify!(counts)
    need(counts == [42, 2, 2, 1, 20], "Kalos R04 must follow the exact 20-door mount")
    ids = load_data("Data/MapInfos.rxdata")
    need(ids.is_a?(Hash) && ids.size == 991 &&
         [1074, 5008, 5010, 5071, 5099, 5109, 5139].all? { |id| ids.key?(id) },
         "Kalos R04 registry or physical Elm is missing")
    santalune = load_data("Data/Map5008.rxdata")
    need(santalune.events.keys.sort == [1, 2, 3], "Kalos R04 cannot revise existing Santalune doors")
    [5099,5109].each do |mid|
      need(load_data("Data/Map#{mid}.rxdata").events.empty?, "Kalos R04 receiver or route already occupied")
    end
    leader = load_data("Data/Map5010.rxdata").events[211]
    need(leader && leader.id==211 && leader.name=="KALOS_VIOLA" &&
         [leader.x,leader.y]==[11,2] && leader.pages.size==1 &&
         leader.pages[0].trigger==0 &&
         leader.pages[0].list.map { |cmd| [cmd.code,cmd.parameters] }==[
           [355, ["BlueKalosOpeningBattle.viola"]], [0, []]],
         "Kalos R04 blocked: real Santalune Viola action 5010/e211 not mounted")
    need(defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.ready? &&
         defined?(BlueKalosOpening) && defined?(BlueKalosPostViola) &&
         defined?(BlueRegions) && BlueRegions.known?("KALOS"),
         "Kalos R04 blocked: real battle, story, badge or readiness provider not bound")
    need(defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get),
         "Kalos R04 blocked: native trainer table missing")
    trainer = GameData::Trainer.try_get(:BLUE_KALOS_VIOLA, "Viola", 0)
    expected = [[:SURSKIT, 10, [:QUICKATTACK, :BUBBLE, :WATERSPORT]],
                [:VIVILLON, 12, [:HARDEN, :INFESTATION, :TACKLE]]]
    rows = trainer && trainer.pokemon.map { |row| row.values_at(:species,:level,:moves) }
    need(rows==expected, "Kalos R04 blocked: exact compiled Viola roster missing")
    true
  end
end
