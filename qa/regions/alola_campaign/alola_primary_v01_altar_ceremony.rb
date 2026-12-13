# frozen_string_literal: true
require_relative "alola_primary_v01_captainless_trial"
require_relative "alola_primary_v01_exeggutor_flute"
module BlueAlolaV01AltarCeremony
  T=BlueAlolaV01CaptainlessTrial
  F=BlueAlolaV01ExeggutorFlute
  M=BlueAlolaV01AetherMansion
  W=T::W
  X=T::X
  L=T::L
  A=T::A
  INV=T::INV
  FIELD=:@blue_alola_v01_version_altar
  EDITIONS={
    "ULTRA_SUN"=>["Solgaleo","Lunala",[:NECROZMA,1,50,2,:PRISMARMOR,[:SUNSTEELSTRIKE,:MORNINGSUN,:PSYCHOCUT,:NIGHTSLASH],nil]],
    "ULTRA_MOON"=>["Lunala","Solgaleo",[:NECROZMA,2,50,2,:PRISMARMOR,[:MOONGEISTBEAM,:MOONLIGHT,:PSYCHIC,:POWERGEM],nil]],
  }.freeze
  ACTORS={
    lillie:[2,[29,11],[29,12],"Lillie na plataforma oposta","AlolaV01LillieKanto"],
    flute:[3,[23,11],[23,12],"Lugar da flauta na plataforma oeste",""],
    nebby:[4,[26,10],[26,11],"Nebby entre as duas plataformas","Followers/COSMOEM"],
    necrozma:[5,[26,9],[26,10],"Necrozma fundido no altar","Followers/NECROZMA_1"],
    recon:[6,[30,10],[30,11],"Esquadrão Ultra junto ao altar","AlolaV01KukuiKanto"],
    lusamine:[7,[24,9],[24,10],"Lusamine regressa da fenda","NPC_USUM_Lusamine"],
    guzma:[8,[22,9],[22,10],"Guzma regressa da fenda","AlolaV01SkullGrunt"],
  }.freeze
  PORTS={
    into_altar:[6109,[34,81],11,[14,55],[14,56],8,"Dragon’s Den para altar",[0,6080,26,40,8,0]],
    into_trial:[6080,[52,43],1,[26,41],[26,40],2,"Altar para Dragon’s Den",[0,6109,14,56,2,0]],
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def edition; EDITIONS[M.edition]; end
    def ready?; T.altar_ready? && F.owned? && edition && File.file?("Data/Map6080.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD) || 0
      n if [0,1,2,3,4].include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def warp_pending?; state==4; end
    def solar?; M.edition=="ULTRA_SUN"; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01AltarCeremony.cross?(:#{key})"],dest,[],[]])
    end
    def owns?(tag)
      i,xy,st,label,art=ACTORS.fetch(tag)
      art="Followers/NECROZMA_2" if tag==:necrozma && !solar?
      e=X.actor(6080,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name==art && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AltarCeremony.#{tag}"],[]])
    end
    def lillie
      @outcome=:blocked
      n=state
      return unless n && owns?(:lillie)
      return @outcome=:already_guided unless n==0
      say("Lillie: Você toca a #{F.flute[1]} na plataforma oeste; eu toco a outra aqui.")
      set(1)
      @outcome=:guided
    end
    def flute
      @outcome=:blocked
      return unless state==1 && owns?(:flute)
      return @outcome=:declined unless ask("Tocar a #{F.flute[1]} junto com Lillie?")
      evo,_,spec=edition
      return @outcome=:missing_art unless pbResolveBitmap("Graphics/Characters/Followers/#{evo.upcase}") &&
        pbResolveBitmap("Graphics/Characters/Followers/NECROZMA_#{spec[1]}")
      say("As duas flautas soam juntas. A luz do altar envolve Nebby.")
      pbFadeOutIn do
        $game_self_switches[[6080,4,solar? ? "A" : "B"]]=true
        $game_map.refresh
      end
      say("Lillie: Nebby! Você evoluiu para #{evo}!")
      say("Lusamine e Guzma caem da fenda. Necrozma os segue e se funde à força com Nebby.")
      pbFadeOutIn do
        $game_self_switches[[6080,4,"D"]]=true
        [5,7,8].each { |i| $game_self_switches[[6080,i,"B"]]=true }
        $game_self_switches[[6080,5,"C"]]=true unless solar?
        set(2)
        $game_map.refresh
      end
      @outcome=:fused
    end
    def nebby
      say("Nebby espera que as duas flautas sejam tocadas.") if state==1 && owns?(:nebby)
    end
    def necrozma
      @outcome=:blocked
      return unless state==2 && owns?(:necrozma)
      d=W.play([:altar,:fusion],edition[2],owner:proc { state==2 && owns?(:necrozma) })
      return @outcome=d unless [:won,:retry].include?(d)
      say("A luta termina, mas Necrozma foge pela fenda levando consigo a luz de Alola.")
      pbFadeOutIn do
        $game_self_switches[[6080,5,"D"]]=true
        $game_self_switches[[6080,6,"B"]]=true
        set(3)
        $game_map.refresh
      end
      @outcome=(d==:won ? :ended_victory : :ended_defeat)
    end
    def recon
      @outcome=:blocked
      n=state
      return unless n && n>=3 && owns?(:recon)
      if n==4
        if defined?(BlueAlolaV01UltraReturn) && BlueAlolaV01UltraReturn.returned?
          return @outcome=BlueAlolaV01UltraReturn.revisit
        end
        if defined?(BlueAlolaV01UltraWarpRide) && BlueAlolaV01UltraWarpRide.ready?
          return @outcome=BlueAlolaV01UltraWarpRide.start
        end
        return @outcome=:already_explained
      end
      say("Esquadrão Ultra: Podemos emprestar #{edition[1]} para seguir Necrozma até a Ultra Megalópolis.")
      say("Lillie: Traga Nebby de volta. Nós vamos esperar aqui.")
      set(4)
      @outcome=:warp_explained
    end
    def lusamine
      if defined?(BlueAlolaV01UltraReturn) && BlueAlolaV01UltraReturn.returned?
        return @outcome=BlueAlolaV01UltraReturn.reward
      end
      say("Lusamine: Não dá mais para resolver isso sozinha.") if state && state>=2 && owns?(:lusamine)
    end
    def guzma
      say("Guzma: Não esperava ver um poder desses. Leve a sério o aviso do Esquadrão.") if state && state>=2 && owns?(:guzma)
    end
  end
end
