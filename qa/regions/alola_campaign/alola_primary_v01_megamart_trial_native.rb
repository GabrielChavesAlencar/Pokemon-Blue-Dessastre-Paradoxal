# frozen_string_literal: true
require_relative "alola_primary_v01_megamart_approach_native"
require_relative "alola_primary_v01_megamart_trial"
module AlolaPrimaryV01MegamartTrialProbe
  T=BlueAlolaV01MegamartTrial
  P=AlolaPrimaryV01MegamartApproachProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MEGAMART_PHOTOS_ILLUSION_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MEGAMART_PHOTOS_ILLUSION_REOPEN_OK"
  class << self
    attr_accessor :yes,:fights
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01MegamartTrialProbe.yes; end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag.is_a?(Array) && T::W.tag.first==:megamart_photo
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      mon=b.pbParty(1).first
      key=T::W.tag.last
      A.need([mon.species,mon.level,mon.ability_id]==T::ROSTERS.fetch(key).values_at(0,2,4),
        "Wrong ghost in the Megamart photo")
      AlolaPrimaryV01MegamartTrialProbe.fights<<key
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-megamart-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6104,x,y])
    end
  end
  def self.port(key,blocked:false)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],blocked ? [m,*at] : dst[1,3],blocked ? d : dst[4],timeout:100)
  end
  def self.act(key)
    id,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(id,d,[6104,*at],[6104,*at],d,timeout:190)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Megamart inherited item catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Megamart photos save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Megamart photos need authentic Acerola briefing")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.finder?,"Trainer entered trial without earlier Poké Finder receipt")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.yes=false
    self.fights=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="megamart_photos_v01"
      A.need(A.position==[6066,28,18] && T.state[:round]==0,"Megamart photos did not start at canonical door")
      team=Marshal.dump($player.party)
      H.scene(box) do
        port(:into_aisles)
        walk("conveyor")
        A.need(act(:conveyor)==:declined && fights.empty?,"declining the camera triggered a battle")
        self.yes=true
        pk=Pokemon.new(:ABSOL,84)
        pk.moves=[Pokemon::Move.new(:NIGHTSLASH)]
        pk.heal
        $player.party.replace([pk])
        H.move=:NIGHTSLASH
        A.need(act(:conveyor)==:photographed && act(:conveyor)==:already_photographed,"Gastly photo repeated or was lost")
        walk("cart")
        A.need(act(:cart)==:photographed,"Haunter photo missing")
        walk("dolls")
        A.need(act(:dolls)==:photographed && $game_self_switches[[6104,7,"B"]],"Gengar photo did not reveal false Acerola")
        $player.party.replace(Marshal.load(team))
        walk("illusion")
        self.yes=false
        A.need(act(:illusion)==:left_alone && !T.ready_for_totem?,"leave option opened back room")
        self.yes=true
        A.need(act(:illusion)==:revealed && T.ready_for_totem?,"camera did not reveal false Acerola")
        walk("inner-door")
        port(:into_back)
        walk("totem")
        A.need(act(:totem)==:awaiting_totem,"Totem activated before its own phase")
      end
      A.need(fights==T::SEQ,"incorrect Ghost photo order")
      marker=MARK
    elsif phase=="megamart_photos_v01_cold"
      A.need(A.position==[6104,17,35] && T.ready_for_totem? && T.state[:refused]==3,"photo progress not restored")
      H.scene(box) do
        A.need(act(:totem)==:awaiting_totem,"Totem unexpectedly activated")
        walk("back-return")
        port(:out_back)
        port(:into_back)
        walk("totem")
      end
      A.need(fights.empty?,"prior Megamart ghost battle repeated on reopening")
      marker=COLD
    else
      raise "unknown Megamart photos phase"
    end
    A.need(A.position==[6104,17,35] && T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Megamart photos gave a prize or overwrote the prior save")
    A.need(Game.save("File A",safe:true),"could not save Megamart photos") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6104,8].join(","))
    puts marker
  end
end
