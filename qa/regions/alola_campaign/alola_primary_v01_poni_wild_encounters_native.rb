# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wilds_native"
require_relative "alola_primary_v01_poni_wild_encounters"
module AlolaPrimaryV01PoniWildEncounterProbe
  T=BlueAlolaV01PoniWildEncounters
  P=AlolaPrimaryV01PoniWildsProbe
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PONI_WILDS_GRASS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_WILDS_GRASS_REOPEN_OK"
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-grass-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6074,x,y])
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::Q::M::B::C::F.prepare_catalog!,"Poni grass prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni grass proof outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni grass proof requires actual previous path")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T::P.ready?,"Poni grass stage unavailable")
    point=File.read("Data/alola-primary-v01-poni-grass-anchor.txt").split(",").map { |v| Integer(v) }
    $game_system.encounter_disabled=true
    inv=T::P::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_wild_encounters_v01"
      A.need(A.position==[6074,50,41] && !T.grass?(50,41),"Poni seam became encounter grass")
      H.scene(box) { walk("intro") }
      A.need(A.position==[6074,*point] && T.grass?(*point),"Poni script did not reach its actual Grass tile")
      $game_system.encounter_disabled=false
      A.need($PokemonEncounters.encounter_possible_here? && $PokemonEncounters.encounter_type==:Land,
        "Poni grass did not activate native encounters")
      tallies=Hash.new(0)
      1200.times do
        row=$PokemonEncounters.choose_wild_pokemon(:Land)
        A.need(row && (41..44).cover?(row[1]),"native Poni encounter chosen outside source range")
        p=pbGenerateWildPokemon(row[0],row[1])
        tallies[[p.species,p.form]]+=1
      end
      expected={[:GRANBULL,0]=>0.20,[:PELIPPER,0]=>0.30,[:GASTRODON,1]=>0.10,[:FURFROU,0]=>0.20,[:INKAY,0]=>0.20}
      A.need(tallies.keys.sort==expected.keys.sort && expected.all? { |k,p| (tallies[k]/1200.0-p).abs<0.06 },
        "Poni native generation changed species, form or approximate weights")
      $game_system.encounter_disabled=true
      H.scene(box) { walk("back") }
      mark=MARK
    elsif phase=="poni_wild_encounters_v01_cold"
      A.need(A.position==[6074,50,41] && T.grass?(*point) && !T.grass?(50,41),"Poni encounter ownership shifted on reload")
      mark=COLD
    else
      raise "unknown Poni grass phase"
    end
    A.need(A.position==[6074,50,41] && T::P::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Poni wild generation changed inventory or a prior save")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6074,2].join(","))
    puts mark
  ensure
    $game_system.encounter_disabled=true if $game_system
  end
end
