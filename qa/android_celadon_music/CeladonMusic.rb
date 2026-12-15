# frozen_string_literal: true
# Android Kanto overworld only. No changes to battle hooks, maps, or saves.
module BluePocoCeladonMusic
  MAPS = {
    74=>["Celadon House",40],75=>["Celadon Mansion",40],
    372=>["Celadon City",40],373=>["Centro Pokémon de Celadon",21],
    374=>["Loja de Celadon — 1F (prévia)",21],375=>["Loja de Celadon — 2F (prévia)",21],
    376=>["Loja de Celadon — 3F (prévia)",21],377=>["Loja de Celadon — 4F (prévia)",21],
    378=>["Loja de Celadon — 5F (prévia)",21],379=>["Loja de Celadon — terraço (prévia)",21],
    380=>["Loja de Celadon — elevador (prévia)",21],381=>["Ginásio de Celadon — Erika",25],
    598=>["Celadon Diner",40],599=>["Celadon Hotel",40]
  }.transform_values(&:freeze).freeze

  def self.install!(crypto, proof, lookup=nil)
    return false unless defined?(BlueMusic) && BlueMusic.respond_to?(:apply_map) && BlueMusic.respond_to?(:entry)
    return false unless proof.keys.sort==[21,25,40]
    info=lookup || load_data("Data/MapInfos.rxdata")
    # XP marshaled strings can come back ASCII-8BIT even when names are UTF-8.
    @maps=MAPS.select{|id,(label,_)| info[id] && info[id].name.to_s.b==label.b}.freeze
    @tracks=proof.select do |number,digest|
      file=filename(number)
      File.file?(file) && !File.symlink?(file) && crypto.sha256(File.binread(file))==digest
    end.transform_values(&:freeze).freeze
    BlueMusic.singleton_class.prepend(Overworld) unless BlueMusic.singleton_class.ancestors.include?(Overworld)
    @maps.keys.sort==MAPS.keys.sort && @tracks.keys.sort==proof.keys.sort
  end

  def self.filename(number)
    "Audio/BGM/Blue_Kanto_FRLG_#{number}.ogg"
  end

  def self.apply(game_map)
    return unless @maps && @tracks && game_map
    id=game_map.map_id
    row=@maps[id]
    return unless row && @tracks.key?(row[1])
    # Explicit per-map user choices (including mute) and invalid custom assets
    # retain their original behavior. Do not alter unrelated scenes or battles.
    return if BlueMusic.entry("map",id)
    file=filename(row[1])
    return unless File.file?(file) && !File.symlink?(file)
    map=game_map.instance_variable_get(:@map)
    return unless map
    map.bgm=RPG::AudioFile.new("Blue_Kanto_FRLG_#{row[1]}",85,100)
    map.autoplay_bgm=true
  rescue SystemCallError
    nil
  end

  ERIKA_KEY = "KANTO_124_001"
  ERIKA_TYPE = :BLUE_KANTO_LEADER_ERIKA
  ERIKA_TRACK = 27

  def self.install_erika!(crypto, expected_sha)
    return false unless defined?(BlueKantoPilot) && BlueKantoPilot.respond_to?(:battle)
    return false unless defined?(BlueMusic) && BlueMusic.respond_to?(:entry)
    return false unless Object.private_method_defined?(:pbGetTrainerBattleBGM) &&
                        Object.private_method_defined?(:pbGetTrainerBattleBGMFromType)
    file=filename(ERIKA_TRACK)
    @erika_track=File.file?(file) && !File.symlink?(file) &&
                 crypto.sha256(File.binread(file))==expected_sha
    return false unless @erika_track
    BlueKantoPilot.singleton_class.prepend(ErikaEvent) unless BlueKantoPilot.singleton_class.ancestors.include?(ErikaEvent)
    Object.prepend(ErikaTrainerCue) unless Object.ancestors.include?(ErikaTrainerCue)
    true
  end

  def self.erika_map?
    $game_map && $game_map.map_id==381 && @maps && @maps.key?(381)
  end

  def self.trainer_type_is_erika?(value)
    value=value.id if value.respond_to?(:id)
    value.to_s==ERIKA_TYPE.to_s
  end

  def self.erika_cue
    return nil unless @erika_track && erika_map? && Thread.current[:blue_poco_celadon_erika]
    row=BlueMusic.entry("global","gym")
    return nil if row && row[1]=="mute"
    file=filename(ERIKA_TRACK)
    return nil unless File.file?(file) && !File.symlink?(file)
    RPG::AudioFile.new("Blue_Kanto_FRLG_#{ERIKA_TRACK}",85,100)
  rescue SystemCallError
    nil
  end

  module ErikaEvent
    def battle(type, name, key=nil, version=0)
      thread=Thread.current
      prior=thread[:blue_poco_celadon_erika]
      thread[:blue_poco_celadon_erika]=BluePocoCeladonMusic.erika_map? &&
        type==BluePocoCeladonMusic::ERIKA_TYPE && name=="Erika" &&
        key==BluePocoCeladonMusic::ERIKA_KEY && version==0
      super
    ensure
      thread[:blue_poco_celadon_erika]=prior if thread
    end
  end

  module ErikaTrainerCue
    private
    def pbGetTrainerBattleBGM(trainers, *args, **kwargs)
      battlers=Array(trainers)
      if battlers.length==1
        trainer=battlers.first
        if trainer.respond_to?(:trainer_type) && trainer.respond_to?(:name) && trainer.name=="Erika" &&
           BluePocoCeladonMusic.trainer_type_is_erika?(trainer.trainer_type)
          cue=BluePocoCeladonMusic.erika_cue
          return cue if cue
        end
      end
      super
    end

    def pbGetTrainerBattleBGMFromType(type, *args, **kwargs)
      if BluePocoCeladonMusic.trainer_type_is_erika?(type)
        cue=BluePocoCeladonMusic.erika_cue
        return cue if cue
      end
      super
    end
  end

  module Overworld
    def apply_map(game_map)
      prior=super
      BluePocoCeladonMusic.apply(game_map)
      prior
    end
  end
end
