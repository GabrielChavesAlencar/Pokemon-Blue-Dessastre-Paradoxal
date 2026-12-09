# frozen_string_literal: true

# Hosted QA only. No installed game or automatic save loads this module.
module AlolaMelemeleSaveQA
  MARK="ALOLA_AL01BR_NATIVE_MELEMELE_COLD_REOPEN_OK"
  AUTO_MARK="ALOLA_AL01BS_NATIVE_MELEMELE_STEP_AUTOSAVE_OK"
  FIELD=:@blue_alola_melemele_progress_v1
  AT=[6000,14,9].freeze
  REWARDS=[:NORMALIUMZ,:FIGHTINIUMZ,:ALOLA_USUM_RIDE_PAGER].freeze

  def self.need(ok,message)
    AlolaVerdantDenProbe.need(ok,"Melemele save: #{message}")
  end

  def self.slot(saves,name="File A")
    path=File.expand_path(SaveData.get_full_path(name))
    need(File.realpath(File.dirname(path)).casecmp?(saves),"File A is outside the scratch folder")
    path
  end

  def self.record(edition,starter,journey)
    {"version"=>1,"owner"=>journey.fetch("owner"),"trainer"=>journey.fetch("trainer"),
     "edition"=>edition,"starter"=>starter.to_s,"trial"=>"verdant","stamp"=>"melemele","ride"=>"tauros_charge"}
  end

  def self.verify(edition,starter,nonce)
    journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    expected={"owner"=>"alola/#{$player.id}/#{nonce}","trainer"=>$player.id,"edition"=>edition}
    need(journey==expected && AlolaStarterEvent.receipt&.fetch("species")==starter.to_s &&
      $player.party.map(&:species)==[starter],"starter or journey ownership differs")
    actual=$PokemonGlobal.instance_variable_get(FIELD)
    need(actual==record(edition,starter,expected) && AlolaVerdantDenProbe.position==AT &&
      $game_map.events.empty? && !$PokemonGlobal.bicycle && REWARDS.all? { |item| $bag.quantity(item)==1 },
      "progress, position, transient actors, bicycle or rewards differ")
  end

  def self.save!(saves,edition,starter,nonce,proof)
    # Prepended native write-denial stays in effect for all prior map steps.
    need(!AlolaIkiSeamSaveBoundary.active && Dir.empty?(saves) &&
      proof.is_a?(Hash) && proof.frozen? && !$PokemonGlobal.instance_variable_defined?(FIELD),
      "unfinished route, reused slot or save fence still active")
    path=slot(saves)
    $PokemonGlobal.instance_variable_set(FIELD,proof)
    verify(edition,starter,nonce)
    need(Game.save("File A",safe:true) && File.file?(path) && !File.symlink?(path) &&
      Dir.children(saves)==[File.basename(path)],"expected exactly one native disposable save")
    need(SaveData.valid?(SaveData.read_from_file(path)),"the native save is invalid")
  end

  module ExactAutoWrite
    def save_to_file(path,*args,**kwargs,&block)
      expected=AlolaMelemeleSaveQA.auto_target
      if expected
        AlolaMelemeleSaveQA.need(File.expand_path(path).casecmp?(expected),
          "native step attempted a write outside Auto 1")
      end
      super
    end
  end

  def self.auto_target; @auto_target; end

  def self.autosave!(saves,edition,starter,nonce,proof,scene)
    need(!AlolaIkiSeamSaveBoundary.active && Dir.empty?(saves) &&
      proof.is_a?(Hash) && proof.frozen? && !$PokemonGlobal.instance_variable_defined?(FIELD) &&
      SaveData::AUTO_SLOTS==["Auto 1","Auto 2","Auto 3"] && !$player.save_slot &&
      !$PokemonGlobal.ice_sliding,"not a fresh scoped autosave profile")
    $PokemonGlobal.instance_variable_set(FIELD,proof)
    verify(edition,starter,nonce)
    path=slot(saves,"Auto 1")
    SaveData.singleton_class.prepend(ExactAutoWrite)
    @auto_target=path
    original_count=$game_system.save_count
    # Boundary fixture only: the counter is primed, but both steps and
    # the write come from the installed native step callback, not Game.save.
    $player.autosave_steps=298
    probe=AlolaVerdantDenProbe
    probe.door_step(2,[6000,14,10],scene)
    need($player.autosave_steps==299 && Dir.empty?(saves) &&
      $game_system.save_count==original_count,"saved before the 300th step")
    probe.door_step(8,AT,scene)
    need($player.autosave_steps==0 && $game_system.save_count==original_count+1 &&
      !$player.save_slot && File.file?(path) && !File.symlink?(path) &&
      Dir.children(saves)==[File.basename(path)],"the 300th step did not write exactly Auto 1")
    data=SaveData.read_from_file(path)
    need(SaveData.valid?(data) && data.fetch(:player).autosave_steps==0,
      "the step callback did not persist its reset counter")
    before=File.binread(path)
    probe.door_step(2,[6000,14,10],scene)
    probe.door_step(8,AT,scene)
    need($player.autosave_steps==2 && $game_system.save_count==original_count+1 &&
      Dir.children(saves)==[File.basename(path)] && File.binread(path)==before,
      "post-autosave steps duplicated or altered Auto 1")
    verify(edition,starter,nonce)
  ensure
    @auto_target=nil
  end

  def self.reopen!(saves,edition,starter,nonce,phase)
    auto=ENV["BLUE_ALOLA_MELEMELE_SAVE"]=="auto"
    path=slot(saves,auto ? "Auto 1" : "File A")
    need(File.file?(path) && !File.symlink?(path) && Dir.children(saves)==[File.basename(path)],
      "reopen requires only the original disposable File A")
    before=File.binread(path)
    original=$player
    data=SaveData.read_from_file(path)
    need(SaveData.valid?(data),"invalid saved state")
    SaveData.mark_values_as_unloaded
    empty=File.join(File.dirname(saves),"reopen-no-writes")
    Dir.mkdir(empty)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(empty)) do
      Game.load(data)
      need($scene.is_a?(Scene_Map) && !$player.equal?(original),"no fresh map/player on reopen")
      verify(edition,starter,nonce)
      need($player.autosave_steps==0 && !$player.save_slot,"auto slot/counter drifted") if auto
    end
    need(File.binread(path)==before && Dir.empty?(empty) &&
      Dir.children(saves)==[File.basename(path)],"reopen changed the save or wrote another slot")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,auto ? AUTO_MARK : MARK,edition,starter,*AT,1,1,1].join(","))
  end
end
