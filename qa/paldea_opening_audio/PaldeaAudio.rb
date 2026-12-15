# frozen_string_literal: true
# Authenticated Paldea opening soundtrack. No release/media/save side effects.
module BluePocoPaldeaAudio
  FIELD = {8000=>4, 8001=>26, 8002=>28, 8003=>26,
           8012=>27, 8013=>27, 8014=>27, 8027=>3,
           8028=>9, 8029=>15, 8031=>32}.freeze
  WILD = {8028=>10, 8012=>21, 8013=>21, 8014=>21}.freeze
  # Verified in the SHA-sealed v2 opening Story.rb; from-type queries
  # lack actor names and do not grant a named encounter override.
  RIVALS = {
    8000=>[:PALDEAN_SV_NEMONA,"Nemona",7].freeze,
    8012=>[:PALDEAN_SV_NEMONA,"Nemona",7].freeze,
    8028=>[:PALDEA_QA_ARVEN,"Arven",19].freeze
  }.freeze
  TRACKS = (FIELD.values + WILD.values + RIVALS.values.map(&:last) + [11,39,40]).uniq.sort.freeze
  GLOBAL = {wild: "wild", trainer: "trainer", wild_victory: "wildVictory", trainer_victory: "trainerVictory"}.freeze
  FOREGROUND = [:wild, :trainer].freeze
  MAX_ASSET_BYTES = 32 * 1024 * 1024

  def self.asset(number)
    format("Blue_Paldea_SV_%03d.ogg", number)
  end
  def self.active?(id)
    @ready == true && FIELD.key?(id) && BluePocoPaldeaNative.active?(id)
  end
  def self.current_id
    $game_map && $game_map.map_id
  end
  def self.audio(number, victory=false)
    return nil unless TRACKS.include?(number)
    name=asset(number)
    return nil unless File.file?("Audio/BGM/#{name}") && !File.symlink?("Audio/BGM/#{name}") && BlueMusic.valid_track?(name)
    name="../../Audio/BGM/"+name if victory
    RPG::AudioFile.new(name,80,100)
  end
  def self.scripted?(kind)
    current = $PokemonGlobal
    return false unless current
    name = FOREGROUND.include?(kind) ? :nextBattleBGM : :nextBattleVictoryBGM
    current.respond_to?(name) && !current.public_send(name).nil?
  end
  def self.explicit_paldea?(cue)
    cue.respond_to?(:name) && cue.name.to_s.match?(%r{(?:\A|/)Blue_Paldea_SV_\d{3}(?:\.ogg)?\z})
  end
  def self.deliberate_mute?(cue,kind)
    (cue.respond_to?(:name) && cue.name.to_s.empty?) ||
      BlueMusic.entry("global",GLOBAL.fetch(kind))&.[](1)=="mute"
  end
  def self.named_opponent_cue(id, candidate)
    row=RIVALS[id]
    return nil unless row && defined?(NPCTrainer)
    opponents=candidate.is_a?(Array) ? candidate : [candidate]
    return nil unless opponents.length==1 && opponents.first.is_a?(NPCTrainer)
    opponent=opponents.first
    return nil unless opponent.trainer_type==row[0] && opponent.name==row[1]
    row[2]
  end
  def self.resolve(kind, prior, opponent=nil)
    id=current_id
    return prior unless active?(id)
    return prior if scripted?(kind) || deliberate_mute?(prior,kind) || explicit_paldea?(prior)
    number = case kind
             when :wild then WILD[id]
             when :wild_victory then 11 if WILD.key?(id)
             when :trainer then named_opponent_cue(id,opponent) || 39
             when :trainer_victory then 40
             end
    number ? (audio(number,!FOREGROUND.include?(kind)) || prior) : prior
  end

  module MapDefaults
    def apply_map(game_map)
      result=super
      return result unless game_map && BluePocoPaldeaAudio.active?(game_map.map_id)
      id=game_map.map_id
      return result if BlueMusic.entry("map",id)
      raw=game_map.instance_variable_get(:@map)
      cue=BluePocoPaldeaAudio.audio(BluePocoPaldeaAudio::FIELD.fetch(id))
      if raw && cue
        raw.bgm=cue
        raw.autoplay_bgm=true
      end
      result
    end
  end

  module BattleDefaults
    private
    def pbGetWildBattleBGM(*args,**kw)
      BluePocoPaldeaAudio.resolve(:wild,super)
    end
    def pbGetTrainerBattleBGM(*args,**kw)
      BluePocoPaldeaAudio.resolve(:trainer,super,args[0])
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      BluePocoPaldeaAudio.resolve(:trainer,super)
    end
    def pbGetWildVictoryBGM(*args,**kw)
      BluePocoPaldeaAudio.resolve(:wild_victory,super)
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      BluePocoPaldeaAudio.resolve(:trainer_victory,super)
    end
  end

  # pins is a trusted numeric track index => SHA-256, pinned by the QA
  # packager to the original SV OGGs. No hooks when any required asset is absent.
  def self.install!(crypto,pins)
    return true if @ready
    return false unless defined?(BluePocoPaldeaNative) && defined?(BlueMusic) && defined?(RPG::AudioFile)
    return false unless FIELD.keys.sort == BluePocoPaldeaNative::IDS.sort &&
      FIELD.keys.all?{|id| BluePocoPaldeaNative.active?(id)} &&
      [:apply_map,:entry,:valid_track?].all?{|name| BlueMusic.respond_to?(name)} &&
      BattleDefaults.private_instance_methods(false).all?{|name| Object.private_method_defined?(name)}
    return false unless crypto.respond_to?(:sha256) && pins.is_a?(Hash) && pins.keys.all?{|key| key.is_a?(Integer)}
    return false unless TRACKS.all? do |number|
      pin=pins[number]
      name=asset(number)
      path="Audio/BGM/#{name}"
      next false unless pin.is_a?(String) && /\A[0-9a-f]{64}\z/.match?(pin) &&
        File.file?(path) && !File.symlink?(path) && File.size(path).between?(5,MAX_ASSET_BYTES) &&
        BlueMusic.valid_track?(name)
      bytes=File.binread(path,MAX_ASSET_BYTES+1)
      bytes.start_with?("OggS") && crypto.sha256(bytes)==pin
    end
    BlueMusic.singleton_class.prepend(MapDefaults) unless BlueMusic.singleton_class.ancestors.include?(MapDefaults)
    Object.prepend(BattleDefaults) unless Object.ancestors.include?(BattleDefaults)
    @ready=true
  rescue SystemCallError
    false
  end
end
