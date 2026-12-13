# frozen_string_literal: true
require_relative "alola_primary_v01_aether_approach_native"
require_relative "alola_primary_v01_aether_house"
module AlolaPrimaryV01AetherHouseProbe
  T=BlueAlolaV01AetherHouse
  P=AlolaPrimaryV01AetherApproachProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_HOUSE_HUNTER_ACEROLA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_HOUSE_HUNTER_ACEROLA_REOPEN_OK"
  class << self
    attr_accessor :yes,:count,:lines
  end
  module Dialog
    def say(line); AlolaPrimaryV01AetherHouseProbe.lines<<line; end
    def ask; AlolaPrimaryV01AetherHouseProbe.yes; end
  end
  module Team
    def start_core(npc,*)
      if T.active?
        A.need(npc.trainer_type==T::TYPE && npc.party.map { |p| [p.species,p.level,p.gender] }==[[:ELEKID,32,0]],
          "Hunter party is not his USUM Elekid")
        AlolaPrimaryV01AetherHouseProbe.count+=1
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-house-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6103,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:115)
  end
  def self.act(key)
    i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[6103,*at],[6103,*at],d,timeout:175)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Aether House inherited item catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"House save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"House needs the genuine courtyard and Tapu scene")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"House goals could not install")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialog)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.count=H.commands=0
    self.lines=[]
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_house_v01"
      A.need(A.position==[6067,36,17] && T.state==0,"House not starting at approved door")
      roster=Marshal.dump($player.party)
      H.scene(box) do
        port(:into_house)
        A.need(T.state==0 && !$game_self_switches[[6103,7,"B"]],"Acerola appeared before Hunter")
        walk("hunter")
        A.need(T.state==1 && lines.map { |s| s.split(":").first }==%w[Hau Hunter],"Hau/Hunter introduction did not trigger")
        A.need(act(:hunter)==:declined && count.zero?,"Hunter started unapproved battle")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:hunter)==:retry && T.state==1 && !$game_self_switches[[6103,7,"B"]],
          "Hunter defeat exposed Acerola")
        strong=Pokemon.new(:CAMERUPT,80)
        strong.moves=[Pokemon::Move.new(:FLAMETHROWER)]
        strong.heal
        $player.party.replace([strong])
        H.move=:FLAMETHROWER
        A.need(act(:hunter)==:won && T.state==2 && $game_self_switches[[6103,7,"B"]],"Hunter did not release Acerola")
        $player.party.replace(Marshal.load(roster))
        walk("hau")
        A.need(act(:hau)==:already_joined,"Hau repeated the entrance")
        walk("captain")
        A.need(act(:acerola)==:advised && act(:acerola)==:already_advised && T.captain_advised?,"Acerola guidance lost or repeated")
        walk("headmaster")
        A.need(act(:headmaster)==:welcomed,"Oranguru was not available")
        walk("playroom")
        port(:into_playroom)
        walk("play-toy")
        walk("play-return")
        port(:out_playroom)
        walk("lobby-return")
        port(:out_house)
      end
      A.need(count==2,"House battle did not exercise defeat and rematch")
      marker=MARK
    elsif phase=="aether_house_v01_cold"
      A.need(A.position==[6067,36,17] && T.captain_advised?,"House captain receipt lost on reopen")
      H.scene(box) do
        port(:into_house)
        walk("hunter")
        A.need(act(:hunter)==:already_won && lines.empty? && count.zero?,"Hunter or Hau restarted on reopening")
        walk("hau")
        walk("captain")
        A.need(act(:acerola)==:already_advised,"Acerola repeated her guidance on cold load")
        walk("headmaster")
        walk("playroom")
        walk("lobby-return")
        port(:out_house)
      end
      marker=COLD
    else
      raise "unknown Aether House phase"
    end
    A.need(A.position==[6067,36,17] && T.captain_advised? && !File.exist?("Data/Map6023.rxdata") &&
      T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"House altered inherited inventory or opened Route 14 early")
    A.need(Game.save("File A",safe:true),"could not save Aether House visit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6103,7].join(","))
    puts marker
  end
end
