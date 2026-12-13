# frozen_string_literal: true
require_relative "alola_primary_v01_mimikyu_trial_native"
require_relative "alola_primary_v01_po_town_request"
module AlolaPrimaryV01PoTownRequestProbe
  T=BlueAlolaV01PoTownRequest
  P=AlolaPrimaryV01MimikyuProbe
  Q=AlolaPrimaryV01MegamartApproachProbe
  C=AlolaPrimaryV01AetherApproachProbe
  D=AlolaPrimaryV01AetherHouseProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PO_TOWN_REQUEST_GRIMSLEY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PO_TOWN_REQUEST_GRIMSLEY_REOPEN_OK"
  class << self
    attr_accessor :yes,:guess,:count,:lines
  end
  module Dialogue
    def say(line); AlolaPrimaryV01PoTownRequestProbe.lines<<line; end
    def ask(_line); AlolaPrimaryV01PoTownRequestProbe.yes; end
    def toss; AlolaPrimaryV01PoTownRequestProbe.guess; end
  end
  module Roster
    def start_core(tr,*)
      if T.active?
        team=tr.party.map { |v| [v.species,v.form,v.level,v.gender,v.ability_id,v.moves.map(&:id),v.item_id] }
        A.need(tr.trainer_type==T::TYPE && team==T::ROSTER,"Plumeria rematch not the USUM Route 15 team")
        AlolaPrimaryV01PoTownRequestProbe.count+=1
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
    File.readlines("Data/alola-primary-v01-po-request-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.act(key)
    m,_,i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[m,*at],[m,*at],d,timeout:200)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Po Town request prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Grimsley save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Po Town request must inherit the true Ghostium trial")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Po Town state did not bind")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.guess=3
    self.count=H.commands=0
    self.lines=[]
    inv=T::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="po_request_v01"
      A.need(A.position==[6066,30,18] && T.state==0,"Po Town request did not inherit Acerola's real award")
      team=Marshal.dump($player.party)
      H.scene(box) do
        P.walk("door")
        Q.walk("mart-return")
        Q.port(:out_mart)
        Q.walk("route-return")
        Q.port(:out_route)
        walk("tapu-west")
        C.port(:into_route)
        C.walk("east-yard")
        C.port(:into_yard)
        walk("yard-plumeria")
        A.need(T.state==1 && lines.map { |s| s.split(":").first }==["Plumeria","Hau"],"Plumeria revisit scene absent")
        A.need(act(:plumeria)==:declined && count.zero?,"Plumeria fought after refusal")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:plumeria)==:retry && T.state==1 && !T.po_asked?,"Plumeria loss opened Po Town")
        strong=Pokemon.new(:ALAKAZAM,91)
        strong.moves=[Pokemon::Move.new(:PSYCHIC)]
        strong.heal
        $player.party.replace([strong])
        H.move=:PSYCHIC
        A.need(act(:plumeria)==:won && T.state==2,"Po Town invitation missing after Plumeria")
        $player.party.replace(Marshal.load(team))
        walk("yard-house")
        D.port(:into_house)
        walk("child")
        A.need(act(:child)==:requested && act(:child)==:already_asked && T.po_asked?,"Yungoos rescue not recorded")
        walk("child-return")
        D.port(:out_house)
        walk("yard-return")
        C.port(:out_yard)
        walk("grimsley")
        A.need(act(:grimsley)==:declined && !T.sharpedo_registered?,"canceling coin game registered the ride")
        self.guess=2
        A.need(act(:grimsley)==:registered && act(:grimsley)==:already_registered && T.sharpedo_registered?,
          "Grimsley repeated or failed Sharpedo registration")
      end
      A.need(count==2,"Plumeria revisit did not run loss and rematch")
      marker=MARK
    elsif phase=="po_request_v01_cold"
      A.need(A.position==[6024,34,32] && T.po_asked? && T.sharpedo_registered?,"Po Town or Sharpedo receipt lost")
      H.scene(box) do
        A.need(act(:grimsley)==:already_registered && count.zero? && lines.empty?,"Grimsley repeated on reopen")
      end
      marker=COLD
    else
      raise "unknown Po Town request stage"
    end
    A.need(A.position==[6024,34,32] && T::T::INV.inventory==inv && !File.exist?("Data/Map6025.rxdata") &&
      File.binread(slot)==old && Dir.empty?(box),"Po Town request enabled unmounted Route 16 or rewrote predecessor")
    A.need(Game.save("File A",safe:true),"could not save Po Town request") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6024,3].join(","))
    puts marker
  end
end
