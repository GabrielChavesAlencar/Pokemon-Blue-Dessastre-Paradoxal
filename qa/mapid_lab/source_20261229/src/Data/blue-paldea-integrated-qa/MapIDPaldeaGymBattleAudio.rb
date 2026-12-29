# Exact existing Brassius battle cue for eight authored Paldea gym leaders only.
# No audio assets or other themes changed. Actual native npc/map identity required.
module MapIDPaldeaGymBattleAudio
  extend self
  TRACK="Pokemon SV Gym Leader Battle.ogg".freeze
  PIN="ea118f459f9aa0a14d9af5d0b2d600565d5b0cd64b50560bf19884c9a0dc8c21".freeze
  SIZE=1971107
  OWNERS={8003=>[:PALDEA_QA_KATY,"Katy"],8004=>[:PALDEA_QA_BRASSIUS,"Brassius"],8005=>[:PALDEA_QA_IONO,"Iono"],8006=>[:PALDEA_QA_KOFU,"Kofu"],8009=>[:PALDEA_QA_LARRY,"Larry"],8010=>[:PALDEA_QA_TULIP,"Tulip"],8011=>[:PALDEA_QA_RYME,"Ryme"],8040=>[:PALDEA_QA_GRUSHA,"Grusha"]}.each_value(&:freeze).freeze
  def owner?(foes)
    return false unless defined?(NPCTrainer) && $game_map && $PokemonGlobal && $game_temp
    row=OWNERS[$game_map.map_id]
    return false unless row && !$game_temp.player_transferring
    a=foes.is_a?(Array) ? foes : [foes]
    a.size==1 && a.first.is_a?(NPCTrainer) && a.first.trainer_type==row[0] && a.first.name==row[1]
  end
  def muted?
    explicit=$PokemonGlobal.respond_to?(:nextBattleBGM) && $PokemonGlobal.nextBattleBGM
    return true if explicit.respond_to?(:name) && explicit.name.to_s.empty?
    row=BlueMusic.entry("global","gym") if defined?(BlueMusic) && BlueMusic.respond_to?(:entry)
    row && row[1]=="mute"
  end
  def digest(bytes)
    # Same exact crypto service used by the installed regional music admissions.
    if defined?(BlueMapIDKalosStartSeal) && BlueMapIDKalosStartSeal.respond_to?(:crypto)
      crypto=BlueMapIDKalosStartSeal.crypto
      return crypto.sha256(bytes) if crypto && crypto.respond_to?(:sha256)
    end
    if defined?(BluePocoBootDigest) && BluePocoBootDigest.respond_to?(:sha256)
      return BluePocoBootDigest.sha256(bytes)
    end
    return Digest::SHA256.hexdigest(bytes) if defined?(Digest::SHA256) && Digest::SHA256.respond_to?(:hexdigest)
    nil
  rescue StandardError,NotImplementedError
    nil
  end
  def audio
    return nil unless defined?(RPG::AudioFile) && defined?(BlueMusic) && BlueMusic.valid_track?(TRACK)
    p="Audio/BGM/#{TRACK}"
    return nil unless File.file?(p) && !File.symlink?(p)
    f=File.stat(p)
    return nil unless f.size==SIZE
    stamp=[f.size,f.mtime.to_f,f.ctime.to_f]
    unless @stamp==stamp
      raw=File.binread(p)
      return nil unless raw.bytesize==SIZE && raw.start_with?("OggS") && digest(raw)==PIN
      f2=File.stat(p)
      return nil unless [f2.size,f2.mtime.to_f,f2.ctime.to_f]==stamp
      @stamp=stamp.freeze
    end
    RPG::AudioFile.new(TRACK,80,100)
  rescue StandardError,NotImplementedError
    nil
  end
  def cue(foes)
    return nil unless owner?(foes) && !muted?
    audio
  end
  module Resolver
    private
    def pbGetTrainerBattleBGM(*args,**kw,&block)
      MapIDPaldeaGymBattleAudio.cue(args[0]) || super
    end
    # Essentials actual start_core passes pbBattleAnimation(bgm,1/3,foe_trainers).
    # Final interception beats an earlier map/default/theme even if its resolver
    # does not delegate. Trainer-vs-wild and two distinct opponents stay untouched.
    def pbBattleAnimation(*args,**kw,&block)
      if [1,3].include?(args[1]) && (cue=MapIDPaldeaGymBattleAudio.cue(args[2]))
        copy=args.dup;copy[0]=cue
        return super(*copy,**kw,&block)
      end
      super
    end
  end
  def install!
    return true if Object.ancestors.include?(Resolver)
    Object.prepend(Resolver)
    true
  end
end
# Deferred native boot: the preload's Paldea02.note base does not exist yet.
module MapIDPaldeaGymBattleAudioBoot
  module Hook
    def note(message)
      ret=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH") && !@mapid_pal_gym_music_note
        if MapIDPaldeaGymBattleAudio.install!
          @mapid_pal_gym_music_note=true
          super("MAPID_PALDEA_GYM_BATTLE_AUDIO_READY 8 exact identities; Brassius existing source")
        end
      end
      ret
    end
  end
end
Paldea02.singleton_class.prepend(MapIDPaldeaGymBattleAudioBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDPaldeaGymBattleAudioBoot::Hook)
