# frozen_string_literal: true
require_relative "alola_primary_v01_paniola_story"
require_relative "alola_primary_v01_tauros_iki"

module BlueAlolaV01StoutlandSearch
  P=BlueAlolaV01Paniola
  T=BlueAlolaV01TaurosCharge
  K=BlueAlolaV01IkiGrandTrial
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  MAP=6043
  MOUNT="Followers/STOUTLAND"
  FRAME=:blue_alola_v01_stoutland_scent_frame
  ENTER=:blue_alola_v01_stoutland_scent_enter
  ROWS={
    3=>[:REPEL,[18,18],[18,17],2],
    4=>[:MOOMOOMILK,[20,12],[20,13],8],
    5=>[:FRESHWATER,[6,14],[7,14],4],
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ranch?
      m=$game_map
      m && m.map_id==MAP && [m.width,m.height]==[56,38]
    end

    def eligible?
      g=$PokemonGlobal
      st=P.state
      ranch? && P.ready? && $game_player && g && st && st["stoutland"] && $bag.quantity(K::PAGER)>0 &&
        !g.bicycle && !g.surfing && !g.diving && !g.ice_sliding && g.bridge.to_i==0 && !pbTerrainTag.must_walk
    end

    def mounted?; @player && @player.equal?($game_player) && eligible?; end

    def dismount!
      old=@player
      @player=nil
      clear_cue!
      if old && old.equal?($game_player) && !old.moving? && !old.move_route_forcing
        old.refresh_charset
        old.set_movement_type(:walking) if ranch? && eligible?
      end
      !!old
    end

    def use_pager
      return dismount! if mounted?
      return false unless eligible? && !$game_temp.in_battle && !$game_temp.player_transferring &&
        !$game_player.moving? && !pbMapInterpreterRunning? &&
        pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      T.dismount!
      @player=$game_player
      @player.set_movement_type(:walking)
      true
    end

    def live_item(id)
      spec=ROWS[id]
      e=ranch? && $game_map.events[id]
      return nil unless spec && e && !$game_self_switches[[MAP,id,"A"]]
      item,tile,*_=spec
      e if [e.x,e.y,e.name,e.trigger]==[*tile,"Alola V01: HiddenItem #{item}",0] &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01StoutlandSearch.truffle(#{id})"],[]])
    end

    def cue
      return nil unless mounted? && Input.press?(Input::BACK) && !$game_temp.in_menu &&
        !$game_temp.in_battle && !pbMapInterpreterRunning?
      x,y=$game_player.x,$game_player.y
      d=ROWS.keys.filter_map do |id|
        e=live_item(id)
        e && (e.x-x).abs+(e.y-y).abs
      end.min
      return :close if d && d<=1
      return :nearby if d && d<=4
      nil
    end

    def clear_cue!
      @badge&.bitmap&.dispose
      @badge&.dispose
      @badge=@visible_type=nil
    end

    def update_cue
      return dismount! if @player && !eligible?
      type=cue
      unless type
        @badge.visible=false if @badge
        return
      end
      unless @badge
        @badge=Sprite.new
        @badge.bitmap=Bitmap.new(28,30)
        @badge.z=99_994
      end
      if @visible_type!=type
        @badge.bitmap.clear
        @badge.bitmap.font.color=type==:close ? Color.new(255,109,95) : Color.new(114,193,255)
        @badge.bitmap.font.bold=true
        @badge.bitmap.draw_text(0,0,28,30,"!",1)
        @visible_type=type
      end
      @badge.x=$game_player.screen_x-14
      @badge.y=$game_player.screen_y-62
      @badge.visible=true
    end

    def truffle(id)
      @outcome=:unavailable
      spec=ROWS[id]
      return unless mounted? && Input.press?(Input::BACK) && spec
      item,tile,stand,face=spec
      e=X.actor(MAP,[56,38],id,tile,stand,face,"Alola V01: HiddenItem #{item}")
      return unless e && e.equal?(live_item(id))
      return @outcome=:missing_catalog unless GameData::Item.exists?(item)
      old=$bag.quantity(item)
      unless $bag.add(item,1)
        BlueAlolaFirstHauPrimary.need($bag.quantity(item)==old,"rejected Ranch pickup changed inventory")
        say("Não há espaço na bolsa. Stoutland ainda consegue farejar o item aqui.")
        return @outcome=:bag_full
      end
      BlueAlolaFirstHauPrimary.need($bag.quantity(item)==old+1,"Ranch pickup granted twice")
      $game_self_switches[[MAP,id,"A"]]=true
      $game_map.need_refresh=true
      say("Stoutland encontrou #{GameData::Item.get(item).name}!")
      @outcome=:picked
    end

    def install!
      return false unless T.install!
      Game_Player.prepend(Motion) unless Game_Player.ancestors.include?(Motion)
      EventHandlers.add(:on_frame_update,FRAME,proc { update_cue })
      EventHandlers.add(:on_enter_map,ENTER,proc { dismount! if @player && !ranch? })
      true
    end
  end

  module Motion
    def set_movement_type(type)
      super
      if [:walking,:running,:walking_stopped].include?(type) && !@bumping &&
        !@move_route_forcing && BlueAlolaV01StoutlandSearch.mounted?
        @character_name=MOUNT
        self.move_speed=4.75
      end
    end
  end
end
