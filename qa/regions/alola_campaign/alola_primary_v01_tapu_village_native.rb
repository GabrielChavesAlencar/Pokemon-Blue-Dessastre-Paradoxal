# frozen_string_literal: true
require_relative "alola_primary_v01_route13_native"
require_relative "alola_primary_v01_tapu_wild"
module AlolaPrimaryV01TapuVillageProbe
  T=BlueAlolaV01TapuVillage
  W=BlueAlolaV01TapuWild
  P=AlolaPrimaryV01Route13Probe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_TAPU_RECON_ANGUS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_TAPU_RECON_ANGUS_REOPEN_OK"
  class << self
    attr_accessor :yes,:count,:period,:lines
  end
  module Dialogue
    def say(line); AlolaPrimaryV01TapuVillageProbe.lines << line; end
    def ask; AlolaPrimaryV01TapuVillageProbe.yes; end
  end
  module Clock
    def period; AlolaPrimaryV01TapuVillageProbe.period; end
  end
  module Team
    def start_core(tr,*)
      if T.active
        here=AlolaPrimaryV01TapuVillageProbe
        A.need(tr.trainer_type==T::TYPE && tr.party.map { |p| [p.species,p.level] }==T::ROSTER,
          "Tapu native trainer roster differs")
        here.count+=1
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-tapu-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6007,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:100)
  end
  def self.act(key)
    i,_,at,dir,*_=T::ACTORS.fetch(key)
    J::Y.action(i,dir,[6007,*at],[6007,*at],dir,timeout:200)
    T.outcome
  end
  def self.probe_grass
    $game_system.encounter_disabled=false
    W::SOURCE.fetch(T.edition).each do |period,rows|
      self.period=period
      A.need($PokemonEncounters.encounter_type==:Land,"Tapu grass did not bind native Land")
      census=180.times.map do
        sid,lv=$PokemonEncounters.choose_wild_pokemon(:Land)
        p=GameData::Species.get(sid)
        [p.species,p.form,lv]
      end
      target=rows.map { |sp,f,_| [sp,f] }
      A.need(census.all? { |sp,f,lv| (30..33).cover?(lv) && target.include?([sp,f]) } &&
        census.map { |sp,f,_| [sp,f] }.uniq.sort==target.sort,"wrong Tapu edition or time encounter set")
    end
  ensure
    $game_system.encounter_disabled=true
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Tapu Village inherited catalog missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Tapu save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Tapu needs authentic Cosmog warning")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Tapu scene could not wire map steps")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    W.singleton_class.prepend(Clock)
    W.install!
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.count=H.commands=0
    self.period=:day
    self.lines=[]
    self.yes=false
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    inv=T::INV.inventory
    if phase=="tapu_village_v01"
      A.need(A.position==[6022,1,17] && !T.recon_seen?,"Tapu did not start from genuine Route 13")
      team=Marshal.dump($player.party)
      H.scene(box) do
        port(:into_village)
        walk("arrival")
        speakers=lines.map { |s| s.split(":").first }
        A.need(T.recon_seen? && speakers==["Hau",*T::EDITIONS.fetch(T.edition)],"Tapu Recon scene not owned by the correct pair")
        A.need(act(:hau)==:already_warned,"Hau repeated Recon")
        walk("lanakila")
        A.need(act(:lanakila)==:sealed,"upper Lanakila opened while League is in construction")
        walk("angus")
        mt=[$stats.trainer_battles_won,$stats.trainer_battles_lost]
        ability=$PokemonGlobal.instance_variable_get(T::ABILITY_FIELD)
        $stats.trainer_battles_won=T::MIN_MATCHES-1
        $stats.trainer_battles_lost=0
        $PokemonGlobal.instance_variable_set(T::ABILITY_FIELD,true)
        A.need(act(:angus)==:requirements && count.zero?,"Angus accepted fewer than 160 fights")
        $stats.trainer_battles_won=T::MIN_MATCHES
        $PokemonGlobal.instance_variable_set(T::ABILITY_FIELD,false)
        A.need(act(:angus)==:requirements && count.zero?,"Angus accepted no player ability activation")
        $PokemonGlobal.instance_variable_set(T::ABILITY_FIELD,true)
        A.need(act(:angus)==:declined && count.zero?,"Angus forced undesired battle")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:angus)==:retry && !T.state[:veteran],"Angus defeat opened award")
        strong=Pokemon.new(:LAPRAS,89)
        strong.moves=[Pokemon::Move.new(:ICEBEAM)]
        strong.heal
        $player.party.replace([strong])
        H.move=:ICEBEAM
        A.need(act(:angus)==:given && act(:angus)==:already_given,"Angus gift was not awarded exactly once")
        $stats.trainer_battles_won,$stats.trainer_battles_lost=*mt
        $PokemonGlobal.instance_variable_set(T::ABILITY_FIELD,ability)
        $player.party.replace(Marshal.load(team))
        walk("field")
        probe_grass
      end
      A.need(count==2 && T::INV.inventory==inv.merge(T::GIFT=>inv.fetch(T::GIFT,0)+1),"wrong Tapu challenge or inventory")
      marker=MARK
    elsif phase=="tapu_village_v01_cold"
      A.need(A.position==[6007,16,25] && T.recon_seen? && T.state[:gift],"Tapu proof did not reopen")
      H.scene(box) do
        walk("village-east")
        port(:out_village)
        port(:into_village)
        walk("arrival")
        A.need(act(:hau)==:already_warned && lines.empty?,"Recon repeated after reopening")
      end
      A.need(count.zero? && T::INV.inventory==inv,"Tapu reload duplicated the gift")
      marker=COLD
    else
      raise "unknown Tapu native phase"
    end
    A.need([6023,6024,6071].none? { |mid| File.exist?("Data/Map#{mid}.rxdata") } &&
      File.binread(slot)==old && Dir.empty?(box),"Tapu opened later stages or altered earlier save")
    A.need(Game.save("File A",safe:true),"could not save Tapu visit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6007,4].join(","))
    puts marker
  end
end
