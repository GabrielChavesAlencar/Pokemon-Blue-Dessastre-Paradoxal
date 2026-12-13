# frozen_string_literal: true
require_relative "alola_primary_v01_photo_club_native"
require_relative "alola_primary_v01_mantine_crossing"

module AlolaPrimaryV01MantineCrossingProbe
  T=BlueAlolaV01MantineCrossing
  P=AlolaPrimaryV01PhotoClubProbe
  J=P::J
  N=P::N
  A=P::A
  H=P::H
  MARK="ALOLA_PRIMARY_V01_MANTINE_AKALA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MANTINE_AKALA_REOPEN_OK"
  class << self
    attr_accessor :agree,:cancel,:active_course,:completed_course
  end
  module Lines
    def say(line)
      AlolaPrimaryV01MantineCrossingProbe::J.show_for_qa { super(line) }
    end
    def ask; AlolaPrimaryV01MantineCrossingProbe.agree; end
    def course
      p=AlolaPrimaryV01MantineCrossingProbe
      p.active_course=true
      real=super
      p.completed_course+=1 if real.completed
      real
    ensure
      p.active_course=false
    end
  end
  module CourseInput
    def dir4
      return 6 if AlolaPrimaryV01MantineCrossingProbe.active_course
      super
    end
    def trigger?(key)
      p=AlolaPrimaryV01MantineCrossingProbe
      return p.cancel && key==Input::BACK if p.active_course
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    mid={"hauoli-north"=>6001,"toward-big-wave"=>6011,"lesson"=>6035,"shore"=>6035,
         "to-city"=>6041,"from-city"=>6041}.fetch(tag)
    File.readlines("Data/alola-primary-v01-mantine-crossing-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.port(key,blocked:false)
    map,_,id,_,stand,face,_,args=T::PORTS.fetch(key)
    at=[map,*stand]
    J::Y.action(id,face,at,blocked ? at : args[1,3],blocked ? face : args[4],timeout:100)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(P::P::T.prepare_catalog!,"Hala reward missing from catalogue")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Mantine save outside QA")
    original=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Photo Club predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(T.ready? && T.state && !T.boards?,"Mantine startup without Photo Club or owned port")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Input.singleton_class.prepend(CourseInput)
    T.singleton_class.prepend(Lines)
    self.agree=self.cancel=self.active_course=false
    self.completed_course=0
    bag=P::P::T::INV.inventory
    roster=AlolaPrimaryV01Route2ReconProbe.roster_signature
    old_bp=$player.battle_points
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    case phase
    when "mantine_crossing_v01"
      A.need(A.position==[6001,37,23] && T.state["mantine"]=="untrained","Mantine did not follow Hau's conversation")
      H.scene(box) do
        walk("hauoli-north")
        J::Y.action(14,8,[6001,11,1],[6011,13,34],8,timeout:75)
        walk("toward-big-wave")
        J::Y.action(20,4,[6011,1,19],[6035,44,40],4,timeout:75)
        walk("lesson")
        J::Y.action(6,8,[6035,24,20],[6035,24,20],8,timeout:75)
        A.need(T.outcome==:trained,"Big Wave surf lesson missing")
        walk("shore")
        port(:boards,blocked:true)
        A.need(T.outcome==:declined && $player.battle_points==old_bp,"declining Mantine paid or transferred")
        self.agree=true
        self.cancel=true
        port(:boards,blocked:true)
        A.need(T.outcome==:cancelled && T.state["mantine"]=="trained" && $player.battle_points==old_bp,
          "cancelling the played course paid or transferred")
        self.cancel=false
        port(:boards)
        claim=T.state
        A.need(claim["mantine"]=="sailed" && completed_course==1 &&
          $player.battle_points-old_bp==claim["bp"],"native Mantine course/receipt differs")
        walk("to-city")
        port(:into_city)
        port(:into_beach)
        port(:into_city)
      end
      marker=MARK
    when "mantine_crossing_v01_cold"
      A.need(A.position==[6002,16,21] && T.state["mantine"]=="sailed","Akala arrival lost after reopening")
      H.scene(box) do
        port(:into_beach)
        port(:into_city)
      end
      A.need(completed_course.zero? && $player.battle_points==old_bp,"Akala reopen replayed Mantine or paid again")
      marker=COLD
    else
      raise "unknown Mantine phase"
    end
    A.need(A.position==[6002,16,21] && File.binread(slot)==original && Dir.empty?(box) &&
      P::P::T::INV.inventory==bag && AlolaPrimaryV01Route2ReconProbe.roster_signature==roster,
      "Mantine changed a save, party or inventory")
    A.need(Game.save("File A",safe:true),"could not save arrival in Akala") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6002,3].join(","))
    puts marker
  end
end
