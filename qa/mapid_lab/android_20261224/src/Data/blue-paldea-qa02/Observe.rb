module Paldea02
  module Mode
    def save(*args,**kw,&blk)
      result=super
      Paldea02.note("SAVE result=#{!!result} map=#{$game_map&.map_id}")
      result
    end
    def load(*args,**kw,&blk)
      result=super
      Paldea02.note("CONTINUE map=#{$game_map&.map_id}")
      result
    end
  end
  module View
    def update(*args,&blk)
      out=super
      if $game_map && $game_player
        key=[$game_map.map_id,$game_player.x,$game_player.y]
        if @paldea02pos!=key
          @paldea02pos=key
          music=$game_system&.getPlayingBGM&.name.to_s
          Paldea02.note("FIELD #{key.join(',')} bgm=#{music}")
        end
      end
      out
    end
  end
  module Mother
    def refresh_graphic(*args,**kwargs,&block)
      ev=@character
      answer=super
      if !@paldea02mother && BluePaldeaMomSpriteV2.owner?(ev) && self.bitmap && !self.bitmap.disposed?
        Paldea02.note("MOM_RENDER 8027/e4 #{self.bitmap.width}x#{self.bitmap.height} identity=#{ev.equal?(@character)}")
        @paldea02mother=true
      end
      answer
    end
  end
end
raise "Mom not verified" unless BluePaldeaMomSpriteV2.install!(BlueMapIDKalosStartSeal.crypto)
raise "Field not verified" unless BluePocoPaldeaMedaliField.install!(BlueMapIDKalosStartSeal.crypto)
Game.singleton_class.prepend(Paldea02::Mode)
Scene_Map.prepend(Paldea02::View)
Sprite_Character.prepend(Paldea02::Mother)
Paldea02.note("BIND_OK mom=true field=6 NPC=#{PaldeaTownNpcCosmetics::TARGETS.length}")
