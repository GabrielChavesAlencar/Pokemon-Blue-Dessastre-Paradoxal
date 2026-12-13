# frozen_string_literal: true
require_relative "alola_primary_v01_seaward_rescue_native"
require_relative "alola_primary_v01_melemele_wild"

module AlolaPrimaryV01MelemeleWildProbe
  W=BlueAlolaV01MelemeleWild
  T=AlolaPrimaryV01SeawardRescueProbe
  M=T::M
  J=T::J
  N=T::N
  A=T::A
  MARK="ALOLA_PRIMARY_V01_MELEMELE_WILD_SELECTION_OK"
  def self.walk(tag,area)
    $player.autosave_steps=0
    mid={north:6012,meadow:6036,seaward:6037}.fetch(area)
    File.readlines("Data/alola-primary-v01-melemele-wild-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[mid,x,y])
    end
  end
  def self.sample(area)
    kind=area==:seaward ? :Cave : :Land
    enc=$PokemonEncounters
    beginning=A.position
    $game_system.encounter_disabled=false
    A.need(!enc.encounter_possible_here? && enc.encounter_type.nil?,"encounter leaked to a corridor threshold")
    $game_system.encounter_disabled=true
    walk(area,area)
    $game_system.encounter_disabled=false
    A.need(enc.encounter_possible_here? && enc.encounter_type==kind,"native grass, flowers or cave table absent")
    rows=W.contract.last
    by_species=rows.to_h { |_,id,lo,hi| [id,(lo..hi)] }
    seen=Hash.new(0)
    240.times do
      species,level=enc.choose_wild_pokemon(kind)
      A.need(by_species.key?(species) && by_species[species].include?(level),"native Melemele draw outside reference")
      seen[species]+=1
    end
    # The regional source still preserves the 1% Butterfree even when a small random sample misses it.
    A.need(rows.all? { |weight,id,_,_| weight<9 || seen[id]>0 },"Melemele draw missed a common species")
    puts "ALOLA_PRIMARY_V01_MELEMELE_WILD #{area} #{seen.inspect}"
    $game_system.encounter_disabled=true
    walk("#{area}-back",area)
    A.need(A.position==beginning,"wild-table probe did not return to its checkpoint")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"wild-table save outside QA")
    original=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Seaward predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(T::T.state && T::T.state["seaward"]=="rescued" && A.position==T::BEACH,"wrong wild-table story checkpoint")
    AlolaIkiSeamSaveBoundary.install!
    W.install!
    $game_system.encounter_disabled=true
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    J::H.scene(box) do
      M.port(:into_route)
      sample(:north)
      M.port(:into_meadow)
      sample(:meadow)
      M.walk("skip-lillie")
      M.port(:into_cave)
      sample(:seaward)
      M.port(:out_cave)
      M.walk("back-meadow")
    end
    A.need(A.position==T::BEACH && Dir.empty?(box) && File.binread(slot)==original &&
      !File.exist?("Data/Map6038.rxdata"),"wild-table census wrote a save or opened the coast")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,6036,3].join(","))
    puts MARK
  end
end
