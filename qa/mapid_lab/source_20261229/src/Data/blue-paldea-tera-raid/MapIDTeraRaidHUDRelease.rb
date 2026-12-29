# Standalone timed 2D Tera Raid HUD pilot. No normal battle turn loop, save,
# capture, reward, or map mutation. Scheduler/NativeCombat own all mechanics.
module MapIDTeraRaidHUD
  BGM="Blue_Paldea_Tera_Raid_Battle".freeze
  VICTORY_ME="Blue_Paldea_Tera_Raid_Victory".freeze
  BACKDROPS=%w[whitecrystalcavern darkcrystalcavern].freeze
  class Scene
    attr_reader :scheduler,:combat,:sprites,:menu,:last_view
    def initialize(scheduler,combat,options={})
      @scheduler=scheduler
      @combat=combat
      @options=options
      @sprites={}
      @menu=:main
      @selection=0
      @tera_selected=false
      @events=[]
      @flash_until={}
      @last_signature=nil
      @result_announced=false
      @music_started=false
      @running=false
      @last_ready=false
      @shield_frame_pending=false
      @actor_visuals={}
    end

    def tr(pt,en)
      (defined?(BlueLocale) && BlueLocale.enabled?) ? pt : en
    end
    def x(v); (v*Graphics.width/512.0).round; end
    def y(v); (v*Graphics.height/384.0).round; end
    def now; System.uptime; end
    def c(r,g,b,a=255);Color.new(r,g,b,a);end
    def colors
      @colors ||= {
        navy:c(11,20,42,242),panel:c(23,35,59,235),border:c(64,102,140),
        bright:c(242,250,255),muted:c(162,183,205),gold:c(255,212,91),
        health:c(85,220,153),yellow:c(246,186,65),red:c(231,86,100),
        cyan:c(107,226,250),tera:c(179,127,255),dark:c(7,14,30,220)
      }
    end
    def rect(b,vx,vy,vw,vh,color)
      b.fill_rect(x(vx),y(vy),[x(vx+vw)-x(vx),1].max,[y(vy+vh)-y(vy),1].max,color)
    end
    def text(b,vx,vy,vw,vh,t,align=0,size=16,color=nil)
      b.font.size=[(size*Graphics.height/384.0).round,10].max
      b.font.color=color || colors[:bright]
      b.draw_text(x(vx),y(vy),[x(vx+vw)-x(vx),1].max,[y(vy+vh)-y(vy),1].max,t.to_s,align)
    end
    def panel(b,vx,vy,vw,vh,selected=false,enabled=true)
      rect(b,vx,vy,vw,vh,selected ? colors[:cyan] : colors[:border])
      rect(b,vx+1,vy+1,vw-2,vh-2,enabled ? colors[:panel] : colors[:dark])
    end
    def bar(b,vx,vy,vw,vh,value,total,colour=nil)
      ratio=total.to_f>0 ? (value.to_f/total.to_f).clamp(0.0,1.0) : 0.0
      rect(b,vx,vy,vw,vh,colors[:dark])
      fill=((vw-2)*ratio).round
      color=colour || (ratio<=0.25 ? colors[:red] : ratio<=0.50 ? colors[:yellow] : colors[:health])
      rect(b,vx+1,vy+1,fill,vh-2,color) if fill>0
    end
    def actor_data(i)
      @snapshot[:actors].find{|a|a[:actor]==i}
    end
    def actor_name(i)
      data=actor_data(i)
      return "?" unless data
      b=@combat.battler(i)
      b && b.respond_to?(:name) ? b.name.to_s : GameData::Species.get(data[:species]).name
    end
    def move_name(i,index)
      data=actor_data(i)
      entry=data && data[:moves][index]
      return tr("Golpe","Move") unless entry
      move=GameData::Move.try_get(entry[:id])
      move ? move.name : entry[:id].to_s
    end
    def status_name(status)
      return nil if status.nil? || status==:NONE || status==0
      s=GameData::Status.try_get(status) if defined?(GameData::Status)
      s ? s.name : status.to_s
    end
    def format_timer(value)
      n=[value.to_f.ceil,0].max
      sprintf("%02d:%02d",n/60,n%60)
    end

    def setup_backdrop
      key=@options[:battleback].to_s
      key=@options[:dark] ? "darkcrystalcavern" : "whitecrystalcavern" if key.empty?
      raise ArgumentError,"unrecognized raid battleback" unless BACKDROPS.include?(key)
      path="Graphics/Battlebacks/#{key}_bg"
      raise "Missing staged raid battleback #{path}" unless pbResolveBitmap(path)
      raw=Bitmap.new(pbResolveBitmap(path))
      begin
        bg=BitmapSprite.new(Graphics.width,Graphics.height,@viewport)
        bg.z=0
        bg.bitmap.stretch_blt(Rect.new(0,0,Graphics.width,Graphics.height),raw,Rect.new(0,0,raw.width,raw.height))
        @sprites["backdrop"]=bg
      ensure
        raw.dispose
      end
    end
    def actor_position(i)
      return [256,132,160,116] if i==4
      [64+128*i,195,104,76]
    end
    def visual_key(p)
      [p.species,p.form,p.gender,p.shiny?]
    end
    def fit_actor(i,s)
      vx,vy,mw,mh=actor_position(i)
      s.x=x(vx);s.y=y(vy);s.z=i==4 ? 5 : 10
      raise "Native sprite missing after form change #{i}" unless s.bitmap && s.bitmap.width>0 && s.bitmap.height>0
      scale=[x(mw).to_f/s.bitmap.width,y(mh).to_f/s.bitmap.height,1.75].min
      s.zoom_x=s.zoom_y=scale
    end
    def create_actor(i)
      p=@combat.battler(i).pokemon
      raise "Native raid actor #{i} missing Pokémon" unless p && p.is_a?(Pokemon)
      s=PokemonSprite.new(@viewport)
      begin
        s.setOffset(PictureOrigin::CENTER)
        # Use actual native Pokemon (and its form/shiny), not invented icons.
        # Front sprites make all four raid actors immediately identifiable.
        s.setPokemonBitmap(p,false)
        raise "Missing native sprite for actor #{i}" unless s.bitmap && s.bitmap.width>0 && s.bitmap.height>0
        fit_actor(i,s)
        @actor_visuals[i]=visual_key(p)
        @sprites["actor_#{i}"]=s
      rescue Exception
        s.dispose
        raise
      end
    end
    def audio_exists?(folder,name)
      FileTest.audio_exist?("Audio/#{folder}/#{name}")
    end
    def start_music
      return if @options[:silent] || !$game_system
      # Track is user-supplied and staged by the parent; no fallback to wrong
      # battle music or external sources. Honour the game's existing volume.
      return unless audio_exists?("BGM",BGM)
      @old_bgm=$game_system.getPlayingBGM
      @old_position=(Audio.bgm_pos rescue 0)
      @music_started=true
      pbBGMPlay(BGM)
    end
    def restore_music
      return unless @music_started && $game_system
      if @old_bgm
        if $game_system.respond_to?(:bgm_play_internal,true)
          $game_system.__send__(:bgm_play_internal,@old_bgm,@old_position||0)
        else
          $game_system.bgm_play(@old_bgm)
        end
      else
        pbBGMStop
      end
      @music_started=false
    end
    def start
      return if @running
      @viewport=Viewport.new(0,0,Graphics.width,Graphics.height)
      @viewport.z=1_000_010
      setup_backdrop
      (0..4).each{|i|create_actor(i)}
      hud=BitmapSprite.new(Graphics.width,Graphics.height,@viewport)
      hud.z=30
      @sprites["hud"]=hud
      @last_view=@scheduler.view
      @snapshot=@combat.snapshot
      @total_time=[@last_view[:seconds].to_f,1.0].max
      @running=true
      start_music
      consume_events
      refresh(true)
      Graphics.transition(0)
    rescue Exception
      close
      raise
    end

    def consume_events
      @scheduler.drain_events.each do |e|
        kind=e[:type]
        msg=case kind
        when :start
          @total_time=[e[:limit].to_f,1.0].max
          tr("A Teraincursão começou!","Tera Raid began!")
        when :attack
          @flash_until[4]=now+0.25 if e[:damage].to_i>0
          "#{actor_name(e[:actor])}: #{move_name(e[:actor],e[:move])}  -#{e[:damage]} HP"
        when :boss_attack
          @flash_until[e[:target]]=now+0.22
          "#{actor_name(4)} #{tr('atacou','attacked')} #{actor_name(e[:target])}!"
        when :faint
          if e[:actor]==0 && e[:penalty].to_i>0
            "#{actor_name(e[:actor])} #{tr('desmaiou','fainted')}! -#{e[:penalty]}s"
          else
            "#{actor_name(e[:actor])} #{tr('desmaiou','fainted')}!"
          end
        when :revive
          "#{actor_name(e[:actor])} #{tr('voltou!','returned!')}"
        when :tera
          @flash_until[e[:actor]]=now+0.75
          "#{actor_name(e[:actor])} #{tr('terastalizou!','Terastallized!')}"
        when :cheer
          type={attack:tr("Ataque","Attack"),defense:tr("Defesa","Defense"),heal:tr("Cura","Heal")}[e[:kind]]
          "#{actor_name(e[:actor])}: #{tr('Torcida','Cheer')} #{type}"
        when :shield_on
          @shield_frame_pending=@scheduler.respond_to?(:acknowledge_shield)
          @menu=:main;@selection=0;@tera_selected=false
          tr("O chefe ativou o escudo!","Boss raised its shield!")
        when :shield_break
          tr("O escudo do chefe quebrou!","Boss shield broke!")
        when :boss_script
          { "move"=>tr("O chefe usou um golpe extra!","Boss used an extra move!"),
            "reset_boss"=>tr("O chefe removeu seus efeitos negativos!","Boss cleared its negative effects!"),
            "reset_players"=>tr("O chefe removeu os efeitos do grupo!","Boss cleared the party's effects!"),
            "drain_tera"=>tr("O chefe drenou energia Tera!","Boss drained Tera energy!") }[e[:kind].to_s]
        when :finish
          result_label(e[:outcome])
        end
        @events<<[now,msg] if msg
      end
      @events=@events.last(2)
    end

    def human_ready?; @scheduler.human_ready?;end
    def move_options
      moves=actor_data(0)[:moves]
      moves.each_with_index.map do |entry,i|
        [move_name(0,i),"#{entry[:pp]} PP",human_ready? && entry[:pp].to_i>0 && (!@tera_selected || @scheduler.tera_ready?(0)),i]
      end
    end
    def menu_options
      return [[tr("Continuar","Continue"),"",true,:close]] if @last_view[:outcome]!=:running
      case @menu
      when :main
        [
          [tr("Atacar","Fight"),"",human_ready?,:moves],
          [tr("Torcida","Cheer"),"#{@last_view[:cheers][0]}/3",human_ready? && @last_view[:cheers][0]>0,:cheers],
          [tr("Tera + golpe","Tera + move"),"#{@last_view[:charges][0]}/3",human_ready? && @scheduler.tera_ready?(0),:teramoves],
          [tr("Abandonar","Abandon"),"",true,:confirm]
        ]
      when :moves
        move_options
      when :cheers
        enabled=human_ready? && @last_view[:cheers][0]>0
        [[tr("Mais ataque!","Go all out!"),"",enabled,:attack],
         [tr("Mais defesa!","Hang tough!"),"",enabled,:defense],
         [tr("Cura!","Heal up!"),"",enabled,:heal],
         [tr("Voltar","Back"),"",true,:back]]
      when :confirm
        [[tr("Não, voltar","No, go back"),"",true,:back],
         [tr("Sim, abandonar","Yes, abandon"),"",true,:abandon]]
      else []
      end
    end
    def menu_title
      if @last_view[:outcome]!=:running
        return result_label(@last_view[:outcome])
      end
      case @menu
      when :moves
        @tera_selected ? tr("Terastalizar e selecionar o golpe","Terastallize and select a move") : tr("Selecione o golpe • B: Voltar","Choose a move • B: Back")
      when :cheers
        tr("Escolha uma torcida • B: Voltar","Choose a cheer • B: Back")
      when :confirm
        tr("Sair da Teraincursão? O tempo continua.","Leave the Tera Raid? Time keeps counting.")
      else
        if @last_view[:participants][0][:revive_seconds]
          tr("Aguarde o retorno do seu Pokémon.","Wait for your Pokémon to revive.")
        elsif !human_ready?
          tr("Aguardando sua ação...","Waiting for your action...")
        else
          tr("Sua ação • O chefe e os aliados continuam agindo.","Your action • Boss and allies keep acting.")
        end
      end
    end
    def result_label(outcome)
      case outcome
      when :victory then tr("Vitória! Chefe derrotado.","Victory! Boss defeated.")
      when :timeout then tr("Tempo esgotado.","Time ran out.")
      when :abandoned then tr("Incursão abandonada.","Raid abandoned.")
      else outcome.to_s
      end
    end
    def menu_cell(i,n)
      return [8,334,496,44] if n==1
      [8+250*(i%2),330+24*(i/2),246,22]
    end
    def activate(entry)
      return false unless entry && entry[2]
      cmd=entry[3]
      if @last_view[:outcome]!=:running
        @finished=true if cmd==:close
        return true
      end
      case @menu
      when :main
        @menu= case cmd
          when :moves,:teramoves then :moves
          when :cheers then :cheers
          when :confirm then :confirm
          else :main
        end
        @tera_selected=(cmd==:teramoves)
        @selection=0
      when :moves
        accepted=@scheduler.request_attack(cmd,terastal:@tera_selected)
        @events<<[now,tr("Ação aceita.","Action accepted.")] if accepted
        @menu=:main;@selection=0;@tera_selected=false
        return accepted
      when :cheers
        if cmd==:back
          @menu=:main;@selection=0
        else
          accepted=@scheduler.request_cheer(cmd)
          @events<<[now,tr("Torcida aceita.","Cheer accepted.")] if accepted
          @menu=:main;@selection=0
          return accepted
        end
      when :confirm
        if cmd==:abandon
          @scheduler.abandon
        else
          @menu=:main;@selection=0
        end
      end
      true
    end
    def handle_input
      options=menu_options
      return if options.empty?
      @selection=@selection.clamp(0,options.length-1)
      if Input.trigger?(Input::BACK)
        if @last_view[:outcome]!=:running
          @finished=true
        elsif @menu==:main
          @menu=:confirm;@selection=0
        else
          @menu=:main;@selection=0;@tera_selected=false
        end
        return
      end
      if Input.trigger?(Input::USE)
        activate(options[@selection]);return
      end
      if defined?(Input::MOUSELEFT) && defined?(BlueLabPointer) && Input.trigger?(Input::MOUSELEFT)
        pt=BlueLabPointer.position
        if pt && pt[0] && pt[1]
          choice=options.each_index.find do |i|
            vx,vy,vw,vh=menu_cell(i,options.length)
            pt[0]>=x(vx) && pt[0]<x(vx+vw) && pt[1]>=y(vy) && pt[1]<y(vy+vh)
          end
          if choice
            @selection=choice;activate(options[choice])
          end
        end
        return
      end
      delta=0
      delta=-1 if Input.repeat?(Input::LEFT)
      delta=1 if Input.repeat?(Input::RIGHT)
      delta=-2 if Input.repeat?(Input::UP)
      delta=2 if Input.repeat?(Input::DOWN)
      @selection=(@selection+delta)%options.length if delta!=0
    end

    def draw_top(b,v)
      panel(b,5,4,502,66)
      boss=actor_name(4)
      text(b,16,8,300,22,"#{boss}  •  #{tr('Chefe Tera','Tera Boss')}",0,21)
      shield=v[:shield]
      text(b,315,8,180,22,shield ? tr("ESCUDO ATIVO","SHIELD ACTIVE") : tr("SEM ESCUDO","NO SHIELD"),2,15,shield ? colors[:tera] : colors[:muted])
      bar(b,16,31,365,13,v[:boss_hp],v[:boss_totalhp],shield ? colors[:tera] : nil)
      text(b,385,28,108,19,"#{v[:boss_hp]}/#{v[:boss_totalhp]}",2,13)
      bar(b,16,50,365,11,v[:seconds],@total_time,v[:seconds]<=30 ? colors[:red] : colors[:gold])
      text(b,385,46,108,20,format_timer(v[:seconds]),2,20,v[:seconds]<=30 ? colors[:red] : colors[:gold])
    end
    def draw_participants(b,v)
      v[:participants].each do |row|
        i=row[:actor];cx=3+128*i
        panel(b,cx,224,122,45,i==0,row[:hp]>0)
        label="#{i==0 ? tr('Você','You') : "NPC #{i}"}: #{actor_name(i)}"
        text(b,cx+4,225,114,16,label,0,14)
        if row[:revive_seconds]
          text(b,cx+4,242,114,23,"#{tr('Retorno','Revive')} #{row[:revive_seconds].ceil}s",1,15,colors[:red])
        else
          bar(b,cx+4,243,72,8,row[:hp],row[:totalhp])
          text(b,cx+77,239,41,16,"#{row[:hp]}",2,12)
          status=status_name(actor_data(i)[:status])
          tag=v[:terastal][i] ? "TERA" : "Tera #{v[:charges][i]}/3"
          tag+=" | #{status}" if status
          text(b,cx+4,253,114,14,tag,0,12,v[:terastal][i] ? colors[:tera] : colors[:muted])
        end
      end
    end
    def draw_event_log(b)
      panel(b,5,272,502,30)
      @events.last(2).each_with_index do |(_,msg),i|
        text(b,11,272+i*14,490,14,msg,0,13,i==@events.length-1 ? colors[:bright] : colors[:muted])
      end
    end
    def draw_menu(b)
      panel(b,5,305,502,76)
      text(b,11,305,490,23,menu_title,0,15,@last_view[:outcome]!=:running ? colors[:gold] : colors[:bright])
      options=menu_options
      options.each_with_index do |entry,i|
        vx,vy,vw,vh=menu_cell(i,options.length)
        label,sub,enabled,_=entry
        panel(b,vx,vy,vw,vh,i==@selection,enabled)
        text(b,vx+5,vy,vw-10-(sub.empty? ? 0 : 52),vh,label,0,16,enabled ? colors[:bright] : colors[:muted])
        text(b,vx+vw-52,vy,47,vh,sub,2,13,enabled ? colors[:gold] : colors[:muted]) unless sub.empty?
      end
    end
    def sprite_state
      (0..4).each do |i|
        s=@sprites["actor_#{i}"]
        a=actor_data(i)
        p=@combat.battler(i).pokemon
        key=visual_key(p)
        if @actor_visuals[i]!=key
          s.setPokemonBitmap(p,false)
          fit_actor(i,s)
          @actor_visuals[i]=key
        end
        s.update
        s.opacity=a[:hp]<=0 && i<4 ? 64 : 255
        if @flash_until[i] && now<@flash_until[i]
          s.color=c(255,230,200,130)
        elsif i==4 && @last_view[:shield]
          s.color=c(156,101,255,80)
        elsif a[:tera]
          s.color=c(116,215,255,42)
        else
          s.color=c(0,0,0,0)
        end
      end
    end
    def refresh(force=false)
      v=@last_view
      signature=[v[:outcome],v[:seconds].ceil,v[:boss_hp],v[:shield],v[:charges],v[:terastal],v[:cheers],
        v[:participants].map{|r|[r[:actor],r[:hp],r[:revive_seconds]&.ceil]},@snapshot[:actors].map{|a|[a[:hp],a[:status],a[:tera],a[:moves]]},@menu,@selection,@tera_selected,@events.map(&:last),human_ready?]
      if force || signature!=@last_signature
        @last_signature=signature
        b=@sprites["hud"].bitmap
        b.clear
        pbSetSmallFont(b)
        draw_top(b,v);draw_participants(b,v);draw_event_log(b);draw_menu(b)
      end
      sprite_state
    end
    def frame
      # Never pause the scheduler for menu/confirmation/animations. A real
      # monotonic second passes independent of the player's selected option.
      Graphics.update
      Input.update
      # Previous refresh drew the shield bar/message; Graphics.update above
      # has now presented that frame. Only now release scheduler shield gate.
      if @shield_frame_pending
        @shield_frame_pending=false
        @scheduler.acknowledge_shield if @scheduler.outcome==:running
      end
      @scheduler.tick if @scheduler.outcome==:running
      @last_view=@scheduler.view
      @snapshot=@combat.snapshot
      consume_events
      if @last_view[:outcome]!=:running && !@result_announced
        @result_announced=true;@menu=:main;@selection=0
        if @last_view[:outcome]==:victory && !@options[:silent] && audio_exists?("ME",VICTORY_ME)
          pbMEPlay(VICTORY_ME)
        end
      end
      if @last_view[:outcome]==:running && !human_ready? && [:moves,:cheers].include?(@menu)
        # A KO or queued action invalidates this menu; no stale PP/Tera action.
        @menu=:main;@selection=0;@tera_selected=false
      end
      handle_input unless @shield_frame_pending
      refresh
      @scheduler.outcome
    end
    def run
      start
      frame until @finished
      @scheduler.outcome
    ensure
      close
    end
    def close
      begin
        restore_music
      ensure
        pbDisposeSpriteHash(@sprites) if @sprites && !@sprites.empty?
        @sprites={}
        @viewport&.dispose
        @viewport=nil
        @running=false
      end
    end
  end
end
