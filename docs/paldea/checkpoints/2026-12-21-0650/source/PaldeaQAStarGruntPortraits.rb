# Use the existing Paldea trainer portraits, not the generic placeholder.
module PaldeaQAStarGruntPortraits
  EVENT=:paldea_qa_grunt_portrait_event
  ACTIVE=:paldea_qa_grunt_portrait_active
  ART={
    m:"Graphics/Trainers/BluePaldeaUser_StarGruntM.png",
    f:"Graphics/Trainers/BluePaldeaUser_StarGruntF.png"
  }.freeze
  PINS={"Graphics/Trainers/BluePaldeaUser_StarGruntM.png"=>"013ed10eb22b69176600e4464f409f5bd731b38db9e26f83d335de034717058f","Graphics/Trainers/BluePaldeaUser_StarGruntF.png"=>"fbe4813488de1f3db658845cf53745a305852530c88d0cf77e668b84daa5e50b"}.freeze
  def self.ctx_ok?(ctx)
    ctx && BlueKalosAndroidBoot.owned? && $game_map.equal?(ctx[:map]) && $game_player.equal?(ctx[:player]) &&
      PaldeaStarfall.owned?(ctx[:role],ctx[:crew],ctx[:map],ctx[:event],ctx[:id],ctx[:player])
  end
  module Event
    def on_event(id,event,role,crew=nil)
      return super unless crew && [:guard,:bell].include?(role) && !Thread.current[EVENT]
      ctx={role:role,crew:crew,map:$game_map,event:event,id:id,player:$game_player,turn:0}
      return super unless PaldeaQAStarGruntPortraits.ctx_ok?(ctx)
      begin
        Thread.current[EVENT]=ctx
        super
      ensure
        Thread.current[EVENT]=nil
      end
    end
  end
  module StarBattle
    def native(tag,team)
      ctx=Thread.current[EVENT]
      return super unless !Thread.current[ACTIVE] && PaldeaQAStarGruntPortraits.ctx_ok?(ctx)
      if ctx[:role]==:guard && tag==:"guard_#{ctx[:crew]}"
        sex=ctx[:crew]==:caph ? :f : :m
      elsif ctx[:role]==:bell && tag==:wave
        ctx[:turn]+=1
        sex=(ctx[:turn].odd? ? :m : :f)
      else
        return super
      end
      begin
        Thread.current[ACTIVE]=[ctx,sex].freeze
        super
      ensure
        Thread.current[ACTIVE]=nil
      end
    end
  end
  module TrainerArt
    def front_sprite_filename(tr_type)
      ctx,sex=Thread.current[ACTIVE]
      return super unless tr_type==:PALDEA_STARFALL_QA && ART.key?(sex) &&
        PaldeaStarfallBattles.native_active? && PaldeaQAStarGruntPortraits.ctx_ok?(ctx)
      file=ART.fetch(sex)
      Paldea02.note("PALDEA_QA_STAR_GRUNT_PORTRAIT #{ctx[:role]} #{ctx[:crew]} #{sex}")
      file
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    c=BlueMapIDKalosStartSeal.crypto
    PINS.each do |path,hash|
      b=PaldeaAndroidDisposableProfile.verify!(path,hash,c,100_000)
      raise "Trainer portrait PNG" unless b.start_with?("\x89PNG\r\n\x1a\n".b)
    end
    PaldeaStarfall.singleton_class.prepend(Event)
    PaldeaStarfallBattles.singleton_class.prepend(StarBattle)
    GameData::TrainerType.singleton_class.prepend(TrainerArt)
    Paldea02.note("PALDEA_QA_STAR_GRUNT_PORTRAIT_BOUND")
    true
  end
end
PaldeaQAStarGruntPortraits.bind!
