# frozen_string_literal: true
require "digest"

# Hosted QA only. No installed game or automatic save loads this module.
module AlolaMelemeleSaveQA
  MARK="ALOLA_AL01BR_NATIVE_MELEMELE_COLD_REOPEN_OK"
  FIELD=:@blue_alola_melemele_progress_v1
  AT=[6000,14,9].freeze
  REWARDS=[:NORMALIUMZ,:FIGHTINIUMZ,:ALOLA_USUM_RIDE_PAGER].freeze

  def self.need(ok,message)
    AlolaVerdantDenProbe.need(ok,"Melemele save: #{message}")
  end

  def self.slot(saves)
    path=File.expand_path(SaveData.get_full_path("File A"))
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

  def self.reopen!(saves,edition,starter,nonce,phase)
    path=slot(saves)
    need(File.file?(path) && !File.symlink?(path) && Dir.children(saves)==[File.basename(path)],
      "reopen requires only the original disposable File A")
    hash=Digest::SHA256.file(path).hexdigest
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
    end
    need(Digest::SHA256.file(path).hexdigest==hash && Dir.empty?(empty) &&
      Dir.children(saves)==[File.basename(path)],"reopen changed the save or wrote another slot")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,edition,starter,*AT,1,1,1].join(","))
  end
end
