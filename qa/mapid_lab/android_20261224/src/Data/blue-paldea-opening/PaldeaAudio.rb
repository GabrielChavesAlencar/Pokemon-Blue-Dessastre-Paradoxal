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


  # Optional fast path for media only. The caller must continue independently
  # sealing Ruby code; this never treats file metadata as executable integrity.
  RECEIPT_PATH = "Data/blue-paldea-opening/AudioReceipt.tsv".freeze
  RECEIPT_MAGIC = "PALDEA_AUDIO_RECEIPT_V1".freeze
  OBSERVATION_MAGIC = "PALDEA_AUDIO_OBSERVATION_V1".freeze
  RECEIPT_LIMIT = 8192
  SAMPLE_WIDTH = 1024
  SHA256 = /\A[0-9a-f]{64}\z/

  def self.audio_root
    root=File.realpath(".").b
    return nil if root=="/" || /[\x00-\x1f\x7f]/.match?(root)
    return nil unless File.realpath("Audio/BGM").b==root+"/Audio/BGM"
    root
  end

  def self.track_stamp(stat)
    [stat.size.to_s,
     format("%d.%09d",stat.mtime.to_i,stat.mtime.nsec),
     format("%d.%09d",stat.ctime.to_i,stat.ctime.nsec)]
  end

  # Fixed, bounded three-window sample. Fstat/lstat identity checks are local
  # to this process; no shell-dependent device/inode crosses Android mounts.
  def self.observe_track(number,crypto)
    path="Audio/BGM/"+asset(number)
    pre=File.lstat(path)
    return nil unless pre.file? && pre.size.between?(5,MAX_ASSET_BYTES)
    stamp=track_stamp(pre)
    identity=[pre.dev,pre.ino]
    samples="PALDEA_AUDIO_SAMPLE_V1\0".b
    File.open(path,"rb") do |io|
      live=io.stat
      return nil unless identity==[live.dev,live.ino] && stamp==track_stamp(live)
      offsets=[0,[live.size/2-SAMPLE_WIDTH/2,0].max,[live.size-SAMPLE_WIDTH,0].max].uniq
      offsets.each do |offset|
        io.seek(offset)
        size=[live.size-offset,SAMPLE_WIDTH].min
        chunk=io.read(size)
        return nil unless chunk && chunk.bytesize==size
        return nil if offset==0 && !chunk.start_with?("OggS")
        samples << [offset,size].pack("N2") << chunk
      end
      live=io.stat
      return nil unless identity==[live.dev,live.ino] && stamp==track_stamp(live)
    end
    post=File.lstat(path)
    return nil unless post.file? && identity==[post.dev,post.ino] && stamp==track_stamp(post)
    [number.to_s.rjust(3,"0"),*stamp,crypto.sha256(samples)]
  end

  # Optional read-only deployer aid. Run in the exact game root before and
  # after full-byte device verification; this observation is not a receipt.
  def self.capture_audio_observation(crypto)
    root=audio_root
    return nil unless root && crypto.respond_to?(:sha256)
    entries=TRACKS.map{|number| observe_track(number,crypto)}
    return nil if entries.any?(&:nil?)
    ([[OBSERVATION_MAGIC,root]]+entries).map{|row| row.join("\t")}.join("\n")+"\n"
  rescue SystemCallError,ArgumentError
    nil
  end

  def self.admit_receipt(crypto,pins,receipt_pin)
    return nil unless receipt_pin.is_a?(String) && SHA256.match?(receipt_pin)
    root=audio_root
    return nil unless root && File.lstat(RECEIPT_PATH).file? &&
      File.realpath(RECEIPT_PATH).b==root+"/"+RECEIPT_PATH
    raw=File.binread(RECEIPT_PATH,RECEIPT_LIMIT+1)
    return nil unless raw.bytesize<=RECEIPT_LIMIT && raw.end_with?("\n") && crypto.sha256(raw)==receipt_pin
    lines=raw.split("\n",-1)
    return nil unless lines.shift==[RECEIPT_MAGIC,root].join("\t") && lines.pop=="" && lines.length==TRACKS.length
    TRACKS.zip(lines).to_h do |number,line|
      name=asset(number)
      proof=observe_track(number,crypto)
      return nil unless proof && BlueMusic.valid_track?(name)
      stamp=proof[1,3]
      return nil unless line==[proof[0],pins.fetch(number),*stamp,proof.last].join("\t")
      [number,stamp.freeze]
    end.freeze
  rescue SystemCallError,ArgumentError,KeyError
    nil
  end

  def self.media_unchanged?(number,path)
    stamps=@admitted_audio_stamps
    return true unless stamps
    stat=File.lstat(path)
    stat.file? && track_stamp(stat)==stamps.fetch(number)
  rescue SystemCallError,KeyError
    false
  end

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
    path="Audio/BGM/#{name}"
    return nil unless File.file?(path) && !File.symlink?(path) && BlueMusic.valid_track?(name) &&
      media_unchanged?(number,path)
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

  ART_AUD = {
    trainer: ["Pokemon SV Gym Leader Battle.ogg","ea118f459f9aa0a14d9af5d0b2d600565d5b0cd64b50560bf19884c9a0dc8c21"],
    trainer_victory: ["Pokemon SV Gym Leader Victory.ogg","030bc2c475561ac51deea65dc24126d8659a206ea25832e2407bcdc648fcd44a"]
  }.each_value(&:freeze).freeze

  def self.read_artazon_audio(crypto)
    ART_AUD.transform_values do |name,pin|
      path = "Audio/BGM/#{name}"
      next nil unless File.file?(path) && !File.symlink?(path) && BlueMusic.valid_track?(name)
      stat = File.stat(path)
      next nil unless stat.size.between?(4,20_000_000) && crypto.sha256(File.binread(path)) == pin
      track_stamp(stat)
    end.freeze
  end

  def self.artazon_sound(kind,prior)
    return prior if scripted?(kind) || deliberate_mute?(prior,kind) || explicit_paldea?(prior) ||
      BlueMusic.entry("global",GLOBAL.fetch(kind))
    if defined?(PaldeaArtazonBrassius) && PaldeaArtazonBrassius.native_active? && ART_AUD.key?(kind)
      name = ART_AUD.fetch(kind).first
      path = "Audio/BGM/#{name}"
      if @artazon_stamps && @artazon_stamps[kind] && File.file?(path) && !File.symlink?(path) &&
         track_stamp(File.stat(path)) == @artazon_stamps[kind]
        name = "../../Audio/BGM/#{name}" if kind == :trainer_victory
        return RPG::AudioFile.new(name,80,100)
      end
      return RPG::AudioFile.new("",0,100)
    end
    number = {wild:10,wild_victory:11,trainer:39,trainer_victory:40}[kind]
    audio(number,!FOREGROUND.include?(kind)) || RPG::AudioFile.new("",0,100)
  end

  def self.resolve(kind, prior, opponent=nil)
    id=current_id
    return artazon_sound(kind,prior) if @ready && id == 8004 && BluePocoPaldeaNative.active?(id)
    return prior unless active?(id)
    return prior if scripted?(kind) || deliberate_mute?(prior,kind) || explicit_paldea?(prior)
    number = case kind
             when :wild then WILD.fetch(id,10)
             when :wild_victory then 11
             when :trainer then named_opponent_cue(id,opponent) || 39
             when :trainer_victory then 40
             end
    number ? (audio(number,!FOREGROUND.include?(kind)) || prior) : prior
  end

  module MapDefaults
    def apply_map(game_map)
      result=super
      if game_map && game_map.map_id == 8004 && BluePocoPaldeaNative.active?(8004) &&
         !BlueMusic.entry("map",8004)
        raw=game_map.instance_variable_get(:@map)
        if raw
          raw.bgm=RPG::AudioFile.new("",0,100)
          raw.autoplay_bgm=true
        end
        return result
      end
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
  def self.install!(crypto,pins,receipt_sha256: nil)
    return true if @ready
    return false unless defined?(BluePocoPaldeaNative) && defined?(BlueMusic) && defined?(RPG::AudioFile)
    required_opening=(FIELD.keys+[8004]).sort
    staged_only=[8006,8007,8018,8034,8058].freeze
    actual_ids=BluePocoPaldeaNative::IDS
    return false unless (actual_ids-staged_only).sort==required_opening &&
      (actual_ids & staged_only).sort==staged_only.sort &&
      FIELD.keys.all?{|id| BluePocoPaldeaNative.active?(id)} &&
      [:apply_map,:entry,:valid_track?].all?{|name| BlueMusic.respond_to?(name)} &&
      BattleDefaults.private_instance_methods(false).all?{|name| Object.private_method_defined?(name)}
    return false unless crypto.respond_to?(:sha256) && pins.is_a?(Hash) && pins.keys.all?{|key| key.is_a?(Integer)}
    return false unless TRACKS.all?{|number| pins[number].is_a?(String) && SHA256.match?(pins[number])}
    if !receipt_sha256.nil?
      stamps=admit_receipt(crypto,pins,receipt_sha256)
      return false unless stamps
    else
      pre=TRACKS.to_h{|number| [number,observe_track(number,crypto)]}
      return false if pre.values.any?(&:nil?)
      return false unless full_asset_proof?(crypto,pins)
      return false unless TRACKS.all?{|number| pre.fetch(number)==observe_track(number,crypto)}
      stamps=pre.transform_values{|sample| sample[1,3].freeze}.freeze
    end
    @artazon_stamps = read_artazon_audio(crypto)
    return false unless @artazon_stamps.keys.sort==ART_AUD.keys.sort && @artazon_stamps.values.none?(&:nil?)
    BlueMusic.singleton_class.prepend(MapDefaults) unless BlueMusic.singleton_class.ancestors.include?(MapDefaults)
    Object.prepend(BattleDefaults) unless Object.ancestors.include?(BattleDefaults)
    @admitted_audio_stamps=stamps
    @ready=true
  rescue SystemCallError
    false
  end

  def self.full_asset_proof?(crypto,pins)
    TRACKS.all? do |number|
      pin=pins[number]
      name=asset(number)
      path="Audio/BGM/#{name}"
      next false unless pin.is_a?(String) && /\A[0-9a-f]{64}\z/.match?(pin) &&
        File.file?(path) && !File.symlink?(path) && File.size(path).between?(5,MAX_ASSET_BYTES) &&
        BlueMusic.valid_track?(name)
      bytes=File.binread(path,MAX_ASSET_BYTES+1)
      bytes.start_with?("OggS") && crypto.sha256(bytes)==pin
    end
  end
end
