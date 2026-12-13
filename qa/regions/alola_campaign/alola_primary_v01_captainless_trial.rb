# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_final_valley"
require_relative "alola_primary_v01_owned_wild"
module BlueAlolaV01CaptainlessTrial
  V=BlueAlolaV01VastPoniFinalValley
  W=BlueAlolaV01OwnedWild
  X=V::X
  L=V::L
  A=V::A
  INV=V::INV
  FIELD=:@blue_alola_v01_captainless_trial
  CRYSTAL=:DRAGONIUMZ
  AURA=[:ATTACK,1,:DEFENSE,1,:SPECIAL_ATTACK,1,:SPECIAL_DEFENSE,1,:SPEED,1].freeze
  STARTERS={
    jangmo:[:JANGMOO,0,42,2,:BULLETPROOF,[:BIDE,:TACKLE,:LEER,:HEADBUTT],nil],
    hakamo:[:HAKAMOO,0,44,2,:BULLETPROOF,[:HEADBUTT,:AUTOTOMIZE,:WORKUP,:SKYUPPERCUT],nil],
  }.freeze
  TOTEM=[:KOMMOO,0,49,0,:SOUNDPROOF,[:DRAINPUNCH,:DRAGONCLAW,:THUNDERPUNCH,:POISONJAB],:ROSELIBERRY].freeze
  ALLIES=[
    {species: :NOIVERN, level: 48, ability: :INFILTRATOR, moves: [:BOOMBURST,:SCREECH,:DRAGONPULSE,:AIRSLASH]},
    {species: :SCIZOR, level: 46, ability: :TECHNICIAN, moves: [:LIGHTSCREEN,:PURSUIT,:BULLETPUNCH,:XSCISSOR]},
  ].freeze
  ACTORS={
    tablet:[7,[13,77],[13,78],"Placa da prova sem capitão"],
    jangmo:[8,[14,71],[14,72],"Emboscada de Jangmo-o"],
    hakamo:[9,[14,67],[14,68],"Emboscada de Hakamo-o"],
    pedestal:[10,[14,63],[14,64],"Pedestal de Dragonium Z"],
  }.freeze
  PORTS={
    into_trial:[6079,[52,43],15,[43,5],[43,6],8,"Vale final para Dragon’s Den",[0,6109,14,78,8,0]],
    out_trial:[6109,[34,81],6,[14,79],[14,78],2,"Dragon’s Den para vale final",[0,6079,43,6,2,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless V.trial_ready?
      n=$PokemonGlobal.instance_variable_get(FIELD) || 0
      n if (0..5).include?(n)
    end
    def put(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def altar_ready?; state==5 && $bag.has?(CRYSTAL); end
    def cross?(key)
      n=state
      return false unless n && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      return false unless e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01CaptainlessTrial.cross?(:#{key})"],dest,[],[]])
      if key==:out_trial && (1..3).include?(n)
        put(0)
        [8,9].each { |i| $game_self_switches[[6109,i,"A"]]=false }
        $game_map.need_refresh=true
      end
      true
    end
    def owns?(k)
      i,xy,st,label=ACTORS.fetch(k)
      if [:jangmo,:hakamo].include?(k)
        m=$game_map
        return false unless m && m.map_id==6109 && [m.width,m.height]==[34,81] &&
          A.position==[6109,*st] && $game_player.direction==8
        running=pbMapInterpreter
        e=running&.running? && running.get_self
        return false unless e && e.equal?(m.events[i]) && e.id==i && [e.x,e.y]==xy &&
          e.name=="Alola V01: "+label && e.trigger==1 && !e.through
      else
        e=X.actor(6109,[34,81],i,xy,st,8,"Alola V01: "+label)
      end
      e && e.character_name.empty? && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01CaptainlessTrial.#{k}"],[]])
    end
    def tablet
      @outcome=:blocked
      n=state
      return unless n && owns?(:tablet)
      return @outcome=:already_started unless n==0
      say("A inscrição explica que a primeira prova de Alola não tem capitão. Durante a prova não é permitido capturar Pokémon.")
      return @outcome=:declined unless ask("Começar a Prova sem Capitão?")
      put(1)
      @outcome=:started
    end
    def jangmo; ambush(:jangmo,1); end
    def hakamo; ambush(:hakamo,2); end
    def ambush(key,from)
      @outcome=:blocked
      return unless state==from && owns?(key)
      say(key==:jangmo ? "Um Jangmo-o caiu do teto!" : "Um Hakamo-o saltou para o corredor!")
      result=W.play([:captainless,key],STARTERS.fetch(key),owner:proc { state==from && owns?(key) })
      return @outcome=result unless result==:won
      put(from+1)
      $game_self_switches[[6109,ACTORS[key][0],"A"]]=true
      $game_map.need_refresh=true
      @outcome=:won
    end
    def pedestal
      @outcome=:blocked
      n=state
      return unless n && n>=3 && owns?(:pedestal)
      return @outcome=:already_awarded if altar_ready?
      if n==3
        say("O pedestal emite um brilho. Um Kommo-o Totem protege o cristal.")
        d=W.play([:captainless,:totem],TOTEM,owner:proc { state==3 && owns?(:pedestal) },
          aura:AURA,allies:ALLIES,adaptive_sos:true)
        return @outcome=d unless d==:won
        put(4)
        @outcome=:won
      else
        @outcome=award
      end
    end
    def award
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      before=INV.inventory
      unless $bag.has?(CRYSTAL) || ($bag.can_add?(CRYSTAL,1) && pbReceiveItem(CRYSTAL,1))
        A.need(INV.inventory==before,"full bag lost Dragonium Z")
        return :bag_full
      end
      A.need(INV.inventory==before.merge(CRYSTAL=>[1,before.fetch(CRYSTAL,0)].max),"Dragonium Z duplicated")
      put(5)
      say("Prova concluída! O caminho para o altar está livre.")
      :awarded
    end
  end
end
