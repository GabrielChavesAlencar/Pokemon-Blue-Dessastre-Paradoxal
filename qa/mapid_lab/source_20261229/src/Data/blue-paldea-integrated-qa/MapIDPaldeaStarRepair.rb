# frozen_string_literal: true
# Scoped repair for the five Starfall front guards and the two Mesagoza recruits.
# Uses only existing original art/audio; never edits a map page, save, or story flag.
module MapIDPaldeaStarRepair
  GUARDS={
    [8018,8]=>[:segin,:m], [8021,1]=>[:schedar,:m],
    [8038,1]=>[:navi,:m], [8026,1]=>[:ruchbah,:m],
    [8025,1]=>[:caph,:f]
  }.freeze
  RECRUITS={
    [8002,2]=>[0,:f,:PALDEA_QA_STAR_F],
    [8002,4]=>[2,:m,:PALDEA_QA_STAR_M]
  }.freeze
  FIELD={m:"BluePaldeaAuthor_StarMScarlet",f:"BluePaldeaAuthor_StarFScarlet"}.freeze
  MUSIC="Blue_Paldea_Star_Guard.ogg"
  MEDIA={
    "Graphics/Characters/BluePaldeaAuthor_StarMScarlet.png"=>[25124,"aa9b6c4553cab2dca3add4bb09d2effaef7735c5205918262c980ac2f283666e"],
    "Graphics/Characters/BluePaldeaAuthor_StarFScarlet.png"=>[25286,"2727fce922301e28880c28aa4c6ffa0d073de52394d45a352dd96969fa19c639"],
    "Audio/BGM/Blue_Paldea_Star_Guard.ogg"=>[4919153,"ee5cad08a0610aba0660440710efbca1ab830fcb91c0a1260295ba448611b5e7"]
  }.freeze

  def self.ready?
    @ready==true
  end

  def self.field_sex(event)
    return nil unless ready? && event
    key=[event.map_id,event.id]
    if (r=GUARDS[key])
      return nil unless PaldeaStarfall.bound_role(key[0],key[1],event)==[:guard,r[0]]
      return r[1]
    end
    r=RECRUITS[key]
    return nil unless r && event.name==PaldeaOpeningTeamStar::NPC[r[0]]
    r[1]
  end

  module FieldArt
    def character_name
      original=super
      # The existing refresh/page logic remains authoritative. A defeated,
      # hidden or as-yet-unavailable actor must never become visible.
      return original if !original.is_a?(String) || original.empty?
      sex=MapIDPaldeaStarRepair.field_sex(self)
      sex ? FIELD.fetch(sex) : original
    end
  end

  def self.kind(value)
    return value.trainer_type if value.respond_to?(:trainer_type)
    return value.id if value.respond_to?(:id)
    value
  end

  def self.recruit_sex(type)
    return nil unless ready?
    ctx=Thread.current[PaldeaRouteRecruitAudioQA::NATIVE]
    return nil unless PaldeaRouteRecruitAudioQA.owner?(ctx)
    row=RECRUITS[[ctx[0].map_id,ctx[2].id]]
    row && row[0]==ctx[1] && row[2]==type ? row[1] : nil
  end

  def self.guard_native?(type)
    return false unless ready? && type==:PALDEA_STARFALL_QA &&
      PaldeaStarfallBattles.native_active?
    ctx=Thread.current[PaldeaQATeamStarAudio::NATIVE_KEY]
    return false unless ctx && ctx[:role]==:guard && PaldeaQATeamStarAudio.owner_now?(ctx)
    row=GUARDS[[ctx[:map].map_id,ctx[:id]]]
    row && row[0]==ctx[:crew]
  end

  def self.cue(trainers)
    args=Array(trainers)
    return nil unless args.length==1
    id=kind(args.first)
    return MUSIC if recruit_sex(id) || guard_native?(id)
    nil
  end

  # Mesagoza recruits use the authored front sprite in both editions.
  # The five camp guards' existing native portrait+2x scale hook and the
  # alternating barrage portraits are left intact.
  module RecruitPortrait
    def front_sprite_filename(type)
      sex=MapIDPaldeaStarRepair.recruit_sex(MapIDPaldeaStarRepair.kind(type))
      if sex
        file="Graphics/Trainers/#{FIELD.fetch(sex)}.png"
        return file if File.file?(file)
      end
      super
    end
  end

  module ExactAudio
    private
    def pbGetTrainerBattleBGM(trainers,*args,**kwargs,&block)
      track=MapIDPaldeaStarRepair.cue(trainers)
      return super unless track
      Paldea02.note("MAPID_STAR_GRUNT_AUDIO #{$game_map.map_id} #{track}")
      pbStringToAudioFile(track)
    end
    def pbGetTrainerBattleBGMFromType(type,*args,**kwargs,&block)
      track=MapIDPaldeaStarRepair.cue(type)
      track ? pbStringToAudioFile(track) : super
    end
  end

  def self.bind!
    return true if ready?
    return false unless defined?(PaldeaOpeningTeamStar) && defined?(PaldeaStarfall) &&
      defined?(PaldeaStarfallBattles) && defined?(PaldeaRouteRecruitAudioQA) &&
      defined?(PaldeaQATeamStarAudio) && defined?(Game_Event) && defined?(GameData::TrainerType) &&
      PaldeaQATeamStarAudio.instance_variable_get(:@ready)==true &&
      PaldeaRouteRecruitAudioQA.instance_variable_get(:@ready)==true
    MEDIA.each do |path,(length,digest)|
      return false unless File.file?(path) && File.size(path)==length
      bytes=File.binread(path)
      actual=defined?(MapIDNativeDigestFast) && MapIDNativeDigestFast.try(bytes)
      actual ||= BlueMapIDKalosStartSeal.crypto.sha256(bytes)
      return false unless actual==digest
    end
    # Both author battle portraits already exist and are validated as native PNG.
    FIELD.each_value do |name|
      path="Graphics/Trainers/#{name}.png"
      return false unless File.file?(path) && File.binread(path,8)=="\x89PNG\r\n\x1a\n".b
    end
    Game_Event.prepend(FieldArt) unless Game_Event.ancestors.include?(FieldArt)
    GameData::TrainerType.singleton_class.prepend(RecruitPortrait) unless
      GameData::TrainerType.singleton_class.ancestors.include?(RecruitPortrait)
    Object.prepend(ExactAudio) unless Object.ancestors.include?(ExactAudio)
    @ready=true
    Paldea02.note("MAPID_STAR_GRUNT_READY field=7 music=Battle-Team-Star")
    true
  end

  module Boot
    def note(message)
      result=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        begin
          warn("MAPID_STAR_GRUNT_NOT_READY") unless MapIDPaldeaStarRepair.bind!
        rescue StandardError,ScriptError=>err
          warn("MAPID_STAR_GRUNT_REFUSED: #{err.class}: #{err.message}")
        end
      end
      result
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  end
end

