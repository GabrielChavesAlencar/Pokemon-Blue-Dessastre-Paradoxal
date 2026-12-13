# frozen_string_literal: true
require_relative "alola_primary_v01_altar_ceremony_native"
require_relative "alola_primary_v01_ultra_warp_ride"
module AlolaPrimaryV01UltraWarpRideProbe
  T=BlueAlolaV01UltraWarpRide
  P=AlolaPrimaryV01AltarCeremonyProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_WARP_RIDE_FIRST_WHITE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_WARP_RIDE_FIRST_WHITE_REOPEN_OK"
  class << self
    attr_accessor :yes,:abort,:inputs
  end
  module Choice
    def say(text); J.show_for_qa { super(text) }; end
    def ask(_); AlolaPrimaryV01UltraWarpRideProbe.yes; end
  end
  module PCInput
    def trigger?(key)
      ride=T.current
      return super unless ride
      test=AlolaPrimaryV01UltraWarpRideProbe
      return key==Input::BACK if test.abort
      target=ride.upcoming.first
      return false unless target && target[0]-ride.distance<=3*ride.speed
      lane,kind=target.values_at(1,2)
      lane=(lane+1)%3 if kind==:storm
      turn=lane<ride.lane ? Input::LEFT : lane>ride.lane ? Input::RIGHT : nil
      return false unless turn && key==turn
      test.inputs+=1
      true
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-ultra-city-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6092,x,y])
    end
  end
  def self.board(dest=nil)
    at=[6080,30,11]
    J::Y.action(6,8,at,(dest || at),8,timeout:255)
    T::T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::T::F.prepare_catalog! && T::T::M::B::C::F.prepare_catalog!,
      "Ultra Warp Ride or prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ultra Warp Ride save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Ultra Warp Ride needs authentic altar and Necrozma departure")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Input.singleton_class.prepend(PCInput)
    T.singleton_class.prepend(Choice)
    self.yes=self.abort=false
    self.inputs=0
    inv=T::T::INV.inventory
    dex=[:SOLGALEO,:LUNALA].map { |sp| $player.owned?(sp) }
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="ultra_warp_ride_v01"
      A.need(A.position==[6080,30,11] && T.state==0,"Ultra ride had a fabricated landing")
      H.scene(box) do
        A.need(board==:declined && !T.arrived?,"Ride accepted a declined offer")
        self.yes=self.abort=true
        A.need(board==:aborted && !T.arrived? && T.current.nil?,"Cancelling the ride changed the altar")
        self.abort=false
        A.need(board([6092,26,41])==:arrived && T.arrived? && inputs>0 && T.current.nil?,"PC steering did not reach white wormhole")
        walk(:plaza)
        at=[6092,26,32]
        J::Y.action(1,8,at,at,8,timeout:255)
        A.need(T.briefed?,"Ultra Recon did not greet the player in the plaza")
        walk(:tower)
      end
      mark=MARK
    elsif phase=="ultra_warp_ride_v01_cold"
      A.need(T.briefed? && T.current.nil? && inputs.zero?,"Ultra city arrival or ride sprite leaked into cold save")
      mark=COLD
    else
      raise "unknown Ultra Warp Ride phase"
    end
    A.need(A.position==[6092,26,11] && !File.file?("Data/Map6093.rxdata") &&
      [:SOLGALEO,:LUNALA].map { |sp| $player.owned?(sp) }==dex && T::T::INV.inventory==inv &&
      File.binread(slot)==old && Dir.empty?(box),"Ultra travel awarded mounts, entered unloaded tower, or modified earlier save")
    A.need(Game.save("File A",safe:true),"could not save Ultra Megalopolis landing") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6092,2].join(","))
    puts mark
  ensure
    self.abort=false
  end
end
