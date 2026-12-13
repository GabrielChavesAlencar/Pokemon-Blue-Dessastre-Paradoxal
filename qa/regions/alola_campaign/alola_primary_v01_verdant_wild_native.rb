# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_post_recon_native"
require_relative "alola_primary_v01_verdant_wild"

module AlolaPrimaryV01VerdantWildProbe
  W=BlueAlolaV01VerdantWild
  J=AlolaPrimaryV01VerdantPostReconProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  MARK="ALOLA_PRIMARY_V01_VERDANT_USUM_CAVE_TABLE_NATIVE_OK"
  SAMPLE=600
  FLOOR=[6032,15,26].freeze

  def self.denied
    p=$PokemonEncounters
    A.need(!p.encounter_possible_here? && p.encounter_type.nil? &&
      p.choose_wild_pokemon(:Cave).nil? && !p.encounter_triggered?(:Cave),
      "pre-trial or narrative square exposes Verdant encounters")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(phase=="verdant_wild_v01" && File.dirname(slot).casecmp?(saves) &&
      Dir.children(saves)==[File.basename(slot)],"Verdant wild probe outside QA")
    before=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Verdant post-Recon save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(A.position==J::ROUTE && BlueAlolaV01VerdantPostRecon.state&.fetch("seen") &&
      !File.exist?("Data/Map6012.rxdata"),"wild table needs proven post-trial exit with Route 3 closed")
    W.install!
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    inv=BlueAlolaV01VerdantReward::INV.inventory
    enc=$PokemonEncounters
    catalog=W::ROWS.map { |sp,form,weight| [[sp,form],weight] }.to_h
    observed=Hash.new(0)
    before_route=[enc.encounter_possible_here?,enc.encounter_type]
    tested=0
    H.scene(fence) do
      Y.action(25,2,J::ROUTE,J::STAND,8,timeout:80)
      denied
      N.step(8,FLOOR)
      A.need(A.position==FLOOR && W.rows_here && enc.encounter_type==:Cave && enc.encounter_possible_here?,
        "physical Verdant floor did not provide a native cave encounter")
      receipt=$PokemonGlobal.instance_variable_get(BlueAlolaV01VerdantPostRecon::FIELD)
      begin
        $PokemonGlobal.instance_variable_set(BlueAlolaV01VerdantPostRecon::FIELD,nil)
        denied
      ensure
        $PokemonGlobal.instance_variable_set(BlueAlolaV01VerdantPostRecon::FIELD,receipt)
      end
      A.need(W.rows_here.map(&:first)==[35,35,30] && enc.choose_wild_pokemon(:Land).nil?,
        "wrong weights or leaked a non-Cave type")
      srand(6032)
      highest=$player.party.reject(&:egg?).map(&:level).max || 1
      expected_level=[[highest*45/100,1].max,GameData::GrowthRate.max_level].min
      A.need(BlueCampaign.active? && BlueCampaign.wild_level==expected_level,
        "Verdant test cannot verify the stock Blue wild-level policy")
      SAMPLE.times do
        species,source_level=enc.choose_wild_pokemon(:Cave)
        native=GameData::Species.get(species)
        pair=[native.species,native.form]
        A.need(catalog.key?(pair) && W::LEVELS.include?(source_level),
          "invalid USUM Verdant source draw #{[pair,source_level].inspect}")
        observed[pair]+=1
        balanced=BlueStory.enabled? && BlueStory.cap ? BlueStory.replacement(native,BlueStory.cap) : native
        pokemon=pbGenerateWildPokemon(species,source_level)
        A.need([pokemon.species,pokemon.form,pokemon.level]==[balanced.species,balanced.form,expected_level],
          "Verdant draw changed Blue's species or level policy")
        tested+=1
      end
      A.need(observed.keys.sort==catalog.keys.sort && catalog.all? { |pair,weight| (100.0*observed[pair]/SAMPLE-weight).abs<9 },
        "Verdant native draws are inconsistent with the USUM table #{observed.inspect}")
      N.step(2,J::STAND)
      denied
      J.exit_gallery(J::ROUTE,8)
      A.need([enc.encounter_possible_here?,enc.encounter_type]==before_route,
        "Verdant encounter type or setup leaked onto Route 2")
    end
    A.need(tested==SAMPLE && File.binread(slot)==before && Dir.empty?(fence) &&
      BlueAlolaV01VerdantReward::INV.inventory==inv && !File.exist?("Data/Map6012.rxdata"),
      "Verdant wild distribution probe wrote its QA save, consumed items or opened Route 3")
    puts "ALOLA_PRIMARY_V01_VERDANT_CAVE_DISTRIBUTION #{observed.inspect}"
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,W::MAP,tested].join(","))
    puts MARK
  end
end
