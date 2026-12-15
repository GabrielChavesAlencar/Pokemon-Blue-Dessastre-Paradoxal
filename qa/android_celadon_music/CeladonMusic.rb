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

  module Overworld
    def apply_map(game_map)
      prior=super
      BluePocoCeladonMusic.apply(game_map)
      prior
    end
  end
end
