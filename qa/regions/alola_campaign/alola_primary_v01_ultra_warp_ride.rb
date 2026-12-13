# frozen_string_literal: true
require_relative "alola_primary_v01_altar_ceremony"
require_relative "alola_primary_v01_ultra_ride_course"
module BlueAlolaV01UltraWarpRide
  T=BlueAlolaV01AltarCeremony
  F=BlueAlolaV01AetherDepartPoni
  X=T::X
  L=T::L
  A=T::A
  FIELD=:@blue_alola_v01_first_ultra_warp_ride
  ACTORS={
    host:[1,[26,31],[26,32],"Recon na praça de Ultra Megalopolis"],
    companion:[2,[25,31],[25,32],"Companhia do Esquadrão Ultra"],
  }.freeze
  class << self
    attr_reader :current
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def ready?; T.warp_pending? && File.file?("Data/Map6092.rxdata"); end
    def state
      return nil unless ready?
      r=$PokemonGlobal.instance_variable_get(FIELD) || 0
      r if [0,1,2].include?(r)
    end
    def arrived?; state && state>=1; end
    def briefed?; state==2; end
    def put(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def can_board?
      ready? && T.owns?(:recon) && !$PokemonGlobal.surfing && !$game_temp.in_battle &&
        !$game_temp.player_transferring && $scene.is_a?(Scene_Map) && !@current
    end
    def start
      return :blocked unless can_board?
      return :declined unless ask("Montar em #{T.edition[1]} para seguir por uma fenda branca?")
      return :blocked unless can_board?
      outcome,target=ride_screen(T.edition[1])
      say("Você não alcançou a fenda branca. Pode tentar novamente.") if outcome==:missed
      return outcome unless outcome==:arrived && target==6092 && can_board?
      put(1) unless arrived?
      F.transfer(6092,26,41,8)
      :arrived
    end
    def paint(screen,run,borrowed)
      w,h=screen.width,screen.height
      screen.clear
      screen.fill_rect(0,0,w,h,Color.new(8,11,30))
      1.upto(2) { |i| screen.fill_rect(w*i/3,0,1,h,Color.new(94,87,145)) }
      screen.font.size=22
      screen.font.color=Color.new(243,243,252)
      screen.draw_text(10,2,w-20,30,"Ultra Warp Ride: #{borrowed}",1)
      screen.font.size=16
      screen.draw_text(10,31,w-20,23,"←/→ direção   •   Voltar cancela",1)
      screen.draw_text(10,54,w-20,23,"Energia #{run.energy}   |   Orbes #{run.rings}   |   Distância #{run.distance}",1)
      draw_y=h-52
      run.upcoming.each do |distance,lane,type|
        x=w*(2*lane+1)/6
        y=draw_y-(distance-run.distance)*4
        next unless y>=86 && y<draw_y+1
        c={energy:Color.new(245,190,65),storm:Color.new(205,94,218),white:Color.new(247,246,254)}.fetch(type)
        width=type==:white ? 36 : 14
        screen.fill_rect(x-width/2,y-7,width,14,c)
      end
      x=w*(2*run.lane+1)/6
      screen.fill_rect(x-13,draw_y-7,26,14,Color.new(74,218,228))
    end
    def ride_screen(borrowed)
      scene=Sprite.new
      screen=Bitmap.new(Graphics.width,Graphics.height)
      scene.bitmap=screen
      scene.z=99999
      @current=BlueAlolaV01UltraRideCourse::Ride.new
      loop do
        paint(screen,@current,borrowed)
        Graphics.update
        Input.update
        if Input.trigger?(Input::BACK)
          @current.cancel
        else
          @current.left if Input.trigger?(Input::LEFT)
          @current.right if Input.trigger?(Input::RIGHT)
          @current.advance
        end
        break unless @current.result==:flying
      end
      [@current.result,@current.arrivals_at]
    ensure
      @current=nil
      screen.dispose if screen && !screen.disposed?
      scene.dispose if scene && !scene.disposed?
      Input.update
    end
    def owns?(k)
      i,xy,at,label=ACTORS.fetch(k)
      e=X.actor(6092,[52,43],i,xy,at,8,"Alola V01: "+label)
      e && e.character_name=="AlolaV01KukuiKanto" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01UltraWarpRide.#{k}"],[]])
    end
    def host
      return :blocked unless arrived? && owns?(:host)
      if defined?(BlueAlolaV01UltraReturn) && BlueAlolaV01UltraReturn.available?
        return BlueAlolaV01UltraReturn.poipole
      end
      return :already_briefed if briefed?
      names=T.solar? ? "Phyco e Soliera" : "Dulse e Zossie"
      say("#{names}: Você chegou à Ultra Megalópolis. Necrozma está no topo da Megalo Tower.")
      say("O elevador e a escadaria levam à plataforma. Tenha cuidado: ele está absorvendo a luz da cidade.")
      put(2)
      :briefed
    end
    def companion
      if defined?(BlueAlolaV01UltraReturn) && BlueAlolaV01UltraReturn.available?
        return BlueAlolaV01UltraReturn.return_altar
      end
      say("A torre ainda ilumina a cidade. Se a luz acabar, teremos de depender de quem veio de Alola.") if arrived? && owns?(:companion)
    end
  end
end
