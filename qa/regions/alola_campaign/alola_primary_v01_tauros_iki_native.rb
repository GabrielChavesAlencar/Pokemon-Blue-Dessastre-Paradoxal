# frozen_string_literal: true
require_relative "alola_primary_v01_iki_grand_trial_native"
require_relative "alola_primary_v01_tauros_iki"

module AlolaPrimaryV01TaurosIkiProbe
  T=BlueAlolaV01TaurosCharge
  G=AlolaPrimaryV01IkiGrandTrialProbe
  H=G::H
  N=G::N
  A=G::A
  J=G::J
  STAND=[6000,10,9].freeze
  ROCK=[6000,9,9].freeze
  MARK="ALOLA_PRIMARY_V01_TAUROS_IKI_CHARGE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_TAUROS_IKI_CHARGE_REOPEN_OK"
  class << self
    attr_accessor :charge
  end
  module InputB
    def press?(key)
      return true if key==Input::BACK && AlolaPrimaryV01TaurosIkiProbe.charge
      super
    end
  end
  module Narration
    def show(line)
      AlolaPrimaryV01TaurosIkiProbe::J.show_for_qa { super(line) }
    end
  end
  def self.walk
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-tauros-iki-path.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[6000,x,y])
    end
  end
  def self.pager
    ItemHandlers.triggerUseInField(T::PAGER)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(T::T.prepare_catalog!,"missing native Ride Pager")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Tauros save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Hala predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(T.licensed? && T.install! && !T.mounted?,"Tauros did not start with real Hala registration")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Input.singleton_class.prepend(InputB)
    T.singleton_class.prepend(Narration)
    self.charge=false
    before=T::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    case phase
    when "tauros_iki_v01"
      A.need(A.position==[6000,19,13],"Tauros did not start after Kukui's reward")
      H.scene(box) do
        field=T::T::FIELD
        prev=$PokemonGlobal.instance_variable_get(field)
        begin
          $PokemonGlobal.instance_variable_set(field,nil)
          A.need(pager==0 && !T.mounted?,"Ride Pager worked without Hala's registration")
        ensure
          $PokemonGlobal.instance_variable_set(field,prev)
        end
        walk
        A.need(A.position==STAND && T.owned_rock(9,9),"wrong Tauros rock")
        N.step(4,STAND,false)
        A.need(pager==1 && T.mounted? && !$PokemonGlobal.bicycle &&
          $game_player.character_name==T::MOUNT,"Ride Pager did not select Tauros on foot")
        N.step(4,STAND,false)
        self.charge=true
        begin
          N.step(4,ROCK,false)
        ensure
          self.charge=false
        end
        A.need($game_self_switches[[6000,9,"A"]]==true && !T.owned_rock(9,9),"native charge did not clear its rock")
        J::Y.action(10,4,ROCK,ROCK,4,timeout:75)
        A.need($game_self_switches[[6000,10,"A"]]==true &&
          $PokemonGlobal.instance_variable_get(T::STICKER)["sticker"]=="iki_west_house","Iki sticker not collected")
        A.need(pager==1 && !T.mounted? && !$PokemonGlobal.bicycle &&
          $game_player.character_name!=T::MOUNT,"dismount left ride graphics or bicycle state")
      end
      marker=MARK
    when "tauros_iki_v01_cold"
      A.need(A.position==ROCK && $game_self_switches[[6000,9,"A"]]==true &&
        $game_self_switches[[6000,10,"A"]]==true && !T.owned_rock(9,9),"broken rock or sticker not persisted")
      H.scene(box) do
        N.step(6,STAND)
        N.step(4,ROCK)
      end
      marker=COLD
    else
      raise "unknown Tauros phase"
    end
    A.need(T::T::INV.inventory==before && !T.mounted? && File.binread(slot)==bytes && Dir.empty?(box),
      "Tauros changed inventory, saved unexpectedly, or remained mounted")
    A.need(Game.save("File A",safe:true),"could not save broken Iki rock") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,2].join(","))
    puts marker
  end
end
