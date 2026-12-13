# frozen_string_literal: true
require_relative "alola_primary_v01_tauros_iki_native"
require_relative "alola_primary_v01_photo_club"

module AlolaPrimaryV01PhotoClubProbe
  P=BlueAlolaV01PhotoClub
  T=AlolaPrimaryV01TaurosIkiProbe
  J=T::J
  A=T::A
  N=T::N
  H=T::H
  MARK="ALOLA_PRIMARY_V01_PHOTO_CLUB_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PHOTO_CLUB_REOPEN_OK"
  class << self
    attr_accessor :take,:shot
  end
  module Narration
    def say(line)
      AlolaPrimaryV01PhotoClubProbe::J.show_for_qa { super(line) }
    end
    def ask(_); AlolaPrimaryV01PhotoClubProbe.take; end
    def capture(mon)
      success=super
      AlolaPrimaryV01PhotoClubProbe.shot+=1 if success
      success
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    map={"leave-iki"=>6000,"toward-hauoli"=>6010,"toward-club"=>6001,"hau"=>6001}.fetch(tag,6098)
    File.readlines("Data/alola-primary-v01-photo-club-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[map,x,y])
    end
  end
  def self.port(key)
    map,_,id,_,stand,face,_,args=P::PORTS.fetch(key)
    J::Y.action(id,face,[map,*stand],args[1,3],args[4],timeout:85)
  end
  def self.talk(key)
    map,_,id,_,stand,face,_,_=P::ROWS.fetch(key)
    at=[map,*stand]
    J::Y.action(id,face,at,at,face,timeout:85)
    P.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(P::T.prepare_catalog!,"missing Hala reward item")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Photo Club save outside QA")
    original=File.binread(slot)
    st=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(st),"invalid Photo Club predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(st)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    A.need(P.ready? && P.state,"Photo Club is unavailable without the finish at Iki")
    Input.singleton_class.prepend(J::DialogueInput)
    P.singleton_class.prepend(Narration)
    self.take=false
    self.shot=0
    bag=P::T::INV.inventory
    roster=AlolaPrimaryV01Route2ReconProbe.roster_signature
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    case phase
    when "photo_club_v01"
      A.need(A.position==T::ROCK && P.state["photo_phase"]=="new","Photo Club did not begin from Iki")
      H.scene(box) do
        walk("leave-iki")
        J::Y.action(1,2,[6000,30,36],[6010,8,4],2,timeout:85)
        walk("toward-hauoli")
        J::Y.action(15,4,[6010,3,54],[6001,84,29],4,timeout:85)
        walk("toward-club")
        port(:into_club)
        walk("reception")
        A.need(talk(:reception)==:introduced,"first visit not registered")
        walk("studio")
        A.need(talk(:photo)==:declined && shot.zero?,"refusal took a photograph")
        self.take=true
        A.need(talk(:photo)==:photographed && shot==1,"native frame was not rendered")
        A.need(talk(:photo)==:already_taken && shot==1,"introductory photograph duplicated")
        walk("exit")
        port(:into_city)
        walk("hau")
        A.need(talk(:meet_hau)==:invited,"Hau did not suggest Mantine Surf")
      end
      marker=MARK
    when "photo_club_v01_cold"
      A.need(A.position==[6001,37,23] && P.state["photo_phase"]=="invited" && P.state["photo_subject"],
        "Photo Club story state lost after reopening")
      H.scene(box) { A.need(talk(:meet_hau)==:already_invited && shot.zero?,"Hau invitation repeated") }
      marker=COLD
    else
      raise "unknown photo phase"
    end
    A.need(P.state["photo_phase"]=="invited" && File.binread(slot)==original && Dir.empty?(box) &&
      bag==P::T::INV.inventory && roster==AlolaPrimaryV01Route2ReconProbe.roster_signature,
      "Photo Club altered the team, bag or old save")
    A.need(Game.save("File A",safe:true),"could not save Photo Club story") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6001,2].join(","))
    puts marker
  end
end
