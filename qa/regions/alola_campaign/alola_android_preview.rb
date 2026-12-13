# frozen_string_literal: true
# Local to the isolated Android QA game. Never installed into the normal game.
require_relative "alola_starter_event"
require_relative "alola_primary_v01_native_zones"

module BlueAlolaAndroidPreview
  MARKER="Data/alola-android-preview-v01.txt"
  SLOT_DIR="Alola-QA-Saves"
  MAPS=[6010,6027].freeze
  class << self
    attr_reader :root,:edition
    def seal_storage!
      raise "Alola QA: preview marker missing" unless File.file?(MARKER) && File.file?("Game.ini") &&
        MAPS.all? { |id| File.file?("Data/Map#{id}.rxdata") }
      @edition=File.binread(MARKER).strip
      raise "Alola QA: invalid edition" unless %w[ULTRA_SUN ULTRA_MOON].include?(@edition)
      proposed=File.expand_path(SLOT_DIR,Dir.pwd)
      raise "Alola QA: symlink refused" if File.symlink?(proposed)
      Dir.mkdir(proposed) unless File.directory?(proposed)
      @root=File.realpath(proposed).freeze
      raise "Alola QA: save directory escaped preview" unless @root==proposed
      [:SAVE_DIR,:FILE_PATH].each do |key|
        SaveData.send(:remove_const,key) if SaveData.const_defined?(key,false)
      end
      SaveData.const_set(:SAVE_DIR,@root)
      SaveData.const_set(:FILE_PATH,File.join(@root,"Game.rxdata").freeze)
    end
    def install!
      seal_storage!
      raise "Alola QA: this build has no compatible save API" unless SaveData.respond_to?(:get_full_path,true) &&
        SaveData.respond_to?(:save_to_file,true) && Game.respond_to?(:start_new)
      SaveData.singleton_class.prepend(Storage) unless SaveData.singleton_class.ancestors.include?(Storage)
      p=SaveData.send(:get_full_path,"File A")
      raise "Alola QA: save slot escaped preview" unless allowed?(p)
      Game.singleton_class.prepend(NewGame) unless Game.singleton_class.ancestors.include?(NewGame)
    end
    def install_encounters!
      AlolaPrimaryZones.load_table("Data/alola-primary-v01-6010-zones.csv")
      AlolaPrimaryZones.install!
    end
    def allowed?(path)
      absolute=File.expand_path(path.to_s)
      File.dirname(absolute)==root && !File.symlink?(absolute)
    end
  end
  module Storage
    def get_full_path(slot)
      name=slot.to_s
      invalid=name.empty? || name.bytesize>180 || name=="." || name==".." ||
        name.include?("/") || name.include?("\\") || name.include?(":") || name.match?(/[[:cntrl:]]/)
      raise "Alola QA: bad save slot" if invalid
      path=File.join(BlueAlolaAndroidPreview.root,name+".rxdata")
      raise "Alola QA: save slot escaped preview" unless BlueAlolaAndroidPreview.allowed?(path)
      path
    end
    def save_to_file(path,*args,**options,&block)
      raise "Alola QA: refused external save" unless BlueAlolaAndroidPreview.allowed?(path)
      super
    end
    def read_from_file(path,*args,**options,&block)
      raise "Alola QA: refused external save" unless BlueAlolaAndroidPreview.allowed?(path)
      super
    end
  end
  module NewGame
    def start_new(*args,**opts,&block)
      value=super
      raise "Alola QA: partida inicial inesperada" unless $player && $player.party.empty? &&
        $PokemonGlobal && $map_factory && $game_player
      $map_factory.setup(6027)
      $game_player.moveto(17,4)
      $game_player.turn_generic(2)
      $PokemonEncounters.setup(6027)
      seed="%024x" % rand(2**96)
      raise "Alola QA: início não registrado" unless AlolaStarterEvent.begin_journey(BlueAlolaAndroidPreview.edition,seed)
      $scene=Scene_Map.new
      value
    end
  end
end
