# frozen_string_literal: true
require_relative "alola_primary_v01_route2_seam_native"
require_relative "alola_primary_v01_route2_land"

module AlolaPrimaryV01Route2LandProbe
  X=BlueAlolaV01Route2Land
  U=BlueAlolaV01HauoliNorth
  S=AlolaPrimaryV01Route02SeamProbe
  A=BlueAlolaFirstHauPrimary
  MARK="ALOLA_PRIMARY_V01_ROUTE2_SIX_USUM_LAND_TABLES_NATIVE_OK"
  NO_LAND=[[13,34],[23,28],*(S::GRASS-X::CELLS.keys)].map(&:freeze).freeze
  VISITS={south:[17,23],center_southwest:[23,7],north:[34,3]}.freeze

  TRACE="Data/alola-primary-v01-route2-land-trace.txt"

  def self.trace(step)
    File.open(TRACE,"ab") { |f| f.puts("%.3fs %s" % [System.uptime,step]) }
  end

  def self.assert_denied
    A.need(!$PokemonEncounters.encounter_possible_here? && $PokemonEncounters.encounter_type.nil? &&
      $PokemonEncounters.choose_wild_pokemon(:Land).nil?,"uncertified Route2 cell provided a wild encounter")
  end

  def self.run(phase,nonce,saves,profile)
    trace("entered #{phase}")
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(phase=="route2_land_v01" && File.dirname(slot).casecmp?(saves) &&
      Dir.children(saves)==[File.basename(slot)],"Route2 Land save outside QA")
    prior=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Route2 Land predecessor invalid")
    SaveData.mark_values_as_unloaded
    trace("loading authenticated save")
    Game.load(save)
    trace("save loaded")
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    A.need(A.position==S::ROUTE && U.ready? && !File.exist?("Data/Map6032.rxdata"),
      "Route2 Land phase must use real seam receipt and no adjacent trial")
    X.install!
    count=0
    projections={}
    AlolaPrimaryV01HauProbe.scene(box) do
      $player.autosave_steps=0
      $game_system.encounter_disabled=false
      # These relocate only inside the scratch terrain census. Physical entry
      # and side paths are separately proven by the authentic seam phase.
      trace("starting approved terrain census")
      NO_LAND.each { |xy| $game_player.moveto(*xy); assert_denied }
      X::CELLS.each do |xy,zone|
        $game_player.moveto(*xy)
        A.need(X.rows_here && $PokemonEncounters.encounter_possible_here?,
          "native engine did not expose approved Route2 cell #{xy} #{zone}")
      end
      $game_player.moveto(*VISITS.fetch(:south))
      claim=$PokemonGlobal.instance_variable_get(U::FIELD)
      $PokemonGlobal.instance_variable_set(U::FIELD,nil)
      assert_denied
      $PokemonGlobal.instance_variable_set(U::FIELD,claim)
      srand(6011)
      [false,true].each do |night|
        X.define_singleton_method(:night?) { night }
        VISITS.each do |zone,xy|
          $game_player.moveto(*xy)
          lo,hi,rows=X::AUTHORED.fetch([zone,night ? :night : :day])
          trace("sampling #{zone}, night=#{night}")
          expected=rows.map { |species,form,_| [species,form] }.sort
          seen=[]
          A.need($PokemonEncounters.encounter_type==:Land,"Route2 engine picked the wrong terrain type")
          highest=$player.party.reject(&:egg?).map(&:level).max || 1
          native=[[highest*45/100,1].max,GameData::GrowthRate.max_level].min
          A.need(BlueCampaign.active? && BlueCampaign.wild_level==native,"45% wild balance formula changed")
          180.times do
            spec,level=$PokemonEncounters.choose_wild_pokemon(:Land)
            record=GameData::Species.get(spec)
            pair=[record.species,record.form]
            A.need(expected.include?(pair) && level.between?(lo,hi),"wrong source slot for #{zone}, night #{night}")
            # Validate the exact USUM form before Blue's existing story cap.
            # Native Journey.rb can substitute above-cap species, then
            # generated levels follow the separate 45% party rule.
            balanced=BlueStory.enabled? && BlueStory.cap ? BlueStory.replacement(record,BlueStory.cap) : record
            want=[balanced.species,balanced.form,native]
            mon=pbGenerateWildPokemon(spec,level)
            actual=[mon.species,mon.form,mon.level]
            A.need(actual==want,"Route2 #{zone}, night=#{night}, slot=#{[*pair,level].inspect}, native=#{actual.inspect}, expected=#{want.inspect}")
            projections[pair]=want[0,2] if pair!=want[0,2]
            seen << pair
            count+=1
          end
          A.need(seen.uniq.sort==expected,"one authored Route2 species was never generated")
          trace("sampled #{zone}, night=#{night}; cumulative=#{count}")
        end
      end
      $game_player.moveto(*S::ROUTE[1..2])
      assert_denied
    end
    A.need(count==1080 && File.binread(slot)==prior && Dir.empty?(box),"Route2 Land proof mutated a save or missed a stream")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,6011,count].join(","))
    puts "ALOLA_PRIMARY_V01_ROUTE2_STOCK_SPECIES_PROJECTION #{projections.inspect}"
    puts MARK
  rescue StandardError => error
    trace(error.full_message)
    File.binwrite("Data/alola-home6027-error.txt",error.full_message)
    exit! 1
  end
end
