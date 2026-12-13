# frozen_string_literal: true
require_relative "alola_primary_v01_poni_hope_approach_native"
require_relative "alola_primary_v01_poni_stone_puzzle"
module AlolaPrimaryV01PoniStonePuzzleProbe
  T=BlueAlolaV01PoniStonePuzzle
  P=AlolaPrimaryV01PoniHopeApproachProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  R=AlolaPrimaryV01MachampShoveProbe
  MARK="ALOLA_PRIMARY_V01_HOPE_STONE_PUZZLE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HOPE_STONE_PUZZLE_REOPEN_OK"
  class << self
    attr_accessor :shove
  end
  module InputRide
    def press?(key)
      return true if key==Input::BACK && AlolaPrimaryV01PoniStonePuzzleProbe.shove
      super
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-hope-puzzle-#{k}.csv",chomp:true).each do |ln|
      d,x,y=ln.split(",").map { |v| Integer(v) }
      N.step(d,[6108,x,y])
    end
  end
  def self.push(c,at,state)
    self.shove=true
    N.step(c,[6108,*at])
    A.need(T.state==state,"Machamp moved the wrong stone or left the declared rail")
  ensure
    self.shove=false
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::R::P::P::P::Q::M::B::C::F.prepare_catalog!,"Hope shrine prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Hope shrine save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Hope shrine requires authentic approach with Lillie")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T.ready?,"Hope puzzle hooks or Machamp license unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(InputRide)
    self.shove=false
    inv=T::R::P::P::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_stone_puzzle_v01"
      A.need(A.position==[6077,28,12] && T.state==[0,0] && !T.solved?,"Hope puzzle began pre-solved")
      H.scene(box) do
        J::Y.action(4,8,[6077,28,12],[6108,9,25],8,timeout:160)
        walk("first")
        A.need(T.event(:a) && T.event(:b) && !$game_player.passable?(9,16,8) &&
          !T.cross?(:into_altar) && !T::R.mounted?,"Hope stones did not block ordinary movement")
        A.need(R.pager==1 && T::R.mounted?,"Machamp did not mount inside the ruins")
        [15,14,13,12].each_with_index { |y,i| push(8,[9,y],[i+1,0]) }
        A.need(!T.solved? && !T.cross?(:into_altar),"first block alone opened the altar")
        push(6,[10,12],[4,1])
        walk("loop")
        push(8,[11,12],[4,2])
        push(8,[11,11],[4,3])
        A.need(T.solved? && T.event(:b).through && $game_self_switches[[6108,5,"A"]],
          "second stone did not drop into the hole")
        A.need(R.pager==1 && !T::R.mounted?,"failed to dismount Machamp at the altar approach")
        walk("altar")
        J::Y.action(2,8,[6108,9,4],[6108,29,13],8,timeout:160)
      end
      A.need(A.position==[6108,29,13] && T.solved?,"correct stone puzzle cannot reach Hapu's altar")
      mark=MARK
    elsif phase=="poni_stone_puzzle_v01_cold"
      a,b=T.event(:a),T.event(:b)
      A.need(A.position==[6108,29,13] && T.solved? && a && b && [a.x,a.y,b.x,b.y]==[9,11,11,10] &&
        b.through && !T::R.mounted?,"Hope stones reset or mount leaked on reopen")
      H.scene(box) { J::Y.action(3,2,[6108,29,13],[6108,9,4],2,timeout:160) }
      A.need(A.position==[6108,9,4] && T.solved?,"solved altar portal fails when returning")
      mark=COLD
    else
      raise "unknown Hope puzzle phase"
    end
    A.need(T::R::P::P::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Hope puzzle changed earlier save or bag")
    A.need(Game.save("File A",safe:true),"could not save solved puzzle") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6108,5].join(","))
    puts mark
  ensure
    self.shove=false
  end
end
