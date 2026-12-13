# frozen_string_literal: true
require_relative "alola_primary_v01_lush_corridor_native"
require_relative "alola_primary_v01_lush_forage"

module AlolaPrimaryV01LushForageProbe
  T=BlueAlolaV01LushForage
  P=AlolaPrimaryV01LushCorridorProbe
  J=P::J
  H=P::H
  N=P::N
  A=P::A
  MARK="ALOLA_PRIMARY_V01_MALLOW_FORAGE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MALLOW_FORAGE_REOPEN_OK"
  CHOSEN=[:mago_fomantis,:honey_clear,:root_clear].freeze
  class << self
    attr_accessor :yes
  end
  module Decision
    def ask(_prompt); AlolaPrimaryV01LushForageProbe.yes; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-lush-forage-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6048,x,y])
    end
  end
  def self.port(key)
    i,_,stand,dir,_,a,_=T::GATES.fetch(key)
    J::Y.action(i,dir,[6048,*stand],a[1,3],a[4],timeout:70)
  end
  def self.pick(key)
    i,_,stand,*_=T::SITES.fetch(key)
    at=[6048,*stand]
    J::Y.action(i,8,at,at,8,timeout:80)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T.prepare_catalog!,
      "Lush Jungle regional TM or Forage Bag missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Forage save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Forage needs authentic Lush Jungle arrival")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    P::T.singleton_class.prepend(P::Dialogue)
    T.singleton_class.prepend(Decision)
    self.yes=false
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    A.need(A.position==[6048,16,49],"test not at Mallow's actual position")
    if phase=="lush_forage_v01"
      A.need(T.state && !T.state[:begun] && bag.fetch(T::BAG,0)==0,"Mallow initialized before talking")
      H.scene(box) do
        A.need(P.press(:mallow)==:declined,"Mallow forced a declined trial")
        self.yes=true
        A.need(P.press(:mallow)==:begun,"did not register the Forage Bag")
        [[:berry,"mago",:mago_fomantis],[:honey,"mel",:honey_clear],[:root,"raiz",:root_clear]].each do |region,name,key|
          walk(name+"-go")
          port(:"into_#{region}")
          walk(name+"-gather")
          self.yes=false
          A.need(pick(key)==:declined,"ingredient #{key} collected after refusing")
          self.yes=true
          A.need(pick(key)==:picked && pick(key)==:already_picked,"ingredient #{key} duplicated")
          walk(name+"-back")
          port(:"out_#{region}")
        end
        walk("mallow-return")
        A.need(P.press(:mallow)==:cooking,"Shore cooking did not follow all three choices")
      end
      A.need(T::INV.inventory==bag.merge(T::BAG=>1),"trial ingredients leaked into the ordinary bag")
      marker=MARK
    elsif phase=="lush_forage_v01_cold"
      H.scene(box) do
        A.need(P.press(:mallow)==:prepared,"Mallow recooked/reset the ingredient choices")
      end
      A.need(T::INV.inventory==bag && bag.fetch(T::BAG,0)==1,"Forage Bag duplicated")
      marker=COLD
    else
      raise "unknown Lush foraging phase"
    end
    A.need(T.state[:picks]==CHOSEN && T.state[:cooking] && A.position==[6048,16,49] &&
      File.binread(slot)==old && Dir.empty?(box),"recipe lost choices or escaped the QA save")
    A.need(Game.save("File A",safe:true),"could not save Mallow's cooking preparation") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6048,15].join(","))
    puts marker
  end
end
