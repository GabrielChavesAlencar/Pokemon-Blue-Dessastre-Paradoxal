# frozen_string_literal: true
require_relative "alola_primary_v01_hokulani_observatory"
require_relative "alola_primary_v01_charjabug_roller"
require_relative "alola_primary_v01_owned_wild"

module BlueAlolaV01SophoclesTrial
  P=BlueAlolaV01HokulaniObservatory
  W=BlueAlolaV01OwnedWild
  M=BlueAlolaV01CharjabugRoller
  A=BlueAlolaFirstHauPrimary
  INV=P::P::INV
  FIELD=:@blue_alola_v01_charjabug_roller
  CRYSTAL=:ELECTRIUMZ
  MASK=:ALOLA_USUM_PROFESSOR_MASK
  KEYS=[:nw,:ne,:sw,:se,:reset,:quit].freeze
  LABELS=["Superior esquerdo","Superior direito","Inferior esquerdo","Inferior direito","Reiniciar","Sair"].freeze
  ROSTER=[
    [:ELEKID,0,29,2,:STATIC,[:QUICKATTACK,:THUNDERPUNCH,:LOWKICK,:LEER],nil],
    [:ELECTABUZZ,0,30,2,:STATIC,[:ELECTROBALL,:LIGHTSCREEN,:SWIFT,:THUNDERWAVE],nil],
    [:TOGEDEMARU,0,33,0,:LIGHTNINGROD,[:ZINGZAP,:SPIKYSHIELD,:IRONHEAD,:BOUNCE],:SITRUSBERRY],
  ].freeze
  SOS=[
    {species: :SKARMORY,form:0,level:32,ability: :STURDY,moves:[:STEALTHROCK,:STEELWING,:TAILWIND,:TORMENT]},
    {species: :DEDENNE,form:0,level:31,ability: :PICKUP,moves:[:SUPERFANG,:EERIEIMPULSE,:CHARM,:DISCHARGE]},
  ].freeze

  class << self
    attr_reader :outcome
    def say(line); P.say(line); end
    def ask(line); pbConfirmMessage(line); end

    def prepare_catalog!
      return false unless GameData::Item.exists?(:TOWNMAP)
      unless GameData::Item.exists?(MASK)
        GameData::Item.register(id:MASK,real_name:"Máscara do Professor",real_name_plural:"Máscaras do Professor",
          pocket:GameData::Item.get(:TOWNMAP).pocket,price:0,consumable:false,flags:["KeyItem"],
          real_description:"Molayne pediu para entregar a máscara a Kukui no Jardim de Malie.")
      end
      GameData::Item.get(MASK).is_key_item?
    end

    def state
      return nil unless P.puzzle_ready?
      s=$PokemonGlobal.instance_variable_get(FIELD) || {round:0,moves:[].freeze,crystal:false,mask:false}.freeze
      return nil unless s.is_a?(Hash) && s.keys.sort==[:crystal,:mask,:moves,:round] && (0..3).include?(s[:round]) &&
        s[:moves].is_a?(Array) && s[:moves].length<=128 && (s[:moves]-M::ROTATIONS.keys).empty? &&
        [true,false].include?(s[:crystal]) && [true,false].include?(s[:mask]) &&
        (!s[:crystal] || s[:round]==3) && (!s[:mask] || s[:crystal]) &&
        ($game_self_switches[[6060,10,"B"]]==true)==s[:crystal]
      s
    end
    def mask_given?; state && state[:mask]; end
    def record(s,**change); $PokemonGlobal.instance_variable_set(FIELD,s.merge(**change).freeze); end

    def command_for(level,grid)
      p=pbMessage("Circuito #{level+1}: atual à esquerda, objetivo à direita.\n"+M.picture(level,grid),LABELS,-1)
      p.is_a?(Integer) && (0...KEYS.length).include?(p) ? KEYS[p] : :quit
    end

    def interact
      s=state
      return :blocked unless s && P.owns?(:panel)
      return award(s) if s[:round]==3
      return :busy if W.active?
      until M.solved?(s[:round],(grid=M.board(s[:round],s[:moves])))
        input=command_for(s[:round],grid)
        return :declined if input==:quit
        return :blocked unless P.owns?(:panel) && state==s
        if input==:reset
          record(s,moves:[].freeze)
        elsif M::ROTATIONS.key?(input)
          if s[:moves].length>=128
            say("Use Reiniciar para voltar à montagem inicial da grade.")
            return :too_many_moves
          end
          record(s,moves:(s[:moves]+[input]).freeze)
        else
          return :blocked
        end
        s=state
      end
      return :refused_battle unless ask("O circuito está completo. Quer enfrentar o Pokémon atraído?")
      return :blocked unless P.owns?(:panel) && state==s
      n=s[:round]
      say(n==2 ? "O circuito saiu do controle! O Togedemaru Totem absorveu a descarga e entrou na sala." :
                  "A energia do circuito atraiu um Pokémon selvagem à sala.")
      options=n==2 ? {aura:[:DEFENSE,2],allies:SOS} : {}
      result=W.play([:sophocles,n].freeze,ROSTER.fetch(n),owner: -> { P.owns?(:panel) && state==s },**options)
      return result unless result==:won
      record(s,round:n+1,moves:[].freeze)
      say(n==2 ? "Sophocles: Você concluiu o último circuito e venceu o Totem." :
                  "Sophocles: Funcionou! O próximo circuito está pronto.")
      :won
    end

    def give(item)
      old=INV.inventory
      return true if old.fetch(item,0)>0
      unless $bag.can_add?(item,1) && $bag.add(item,1)
        A.need(INV.inventory==old,"Hokulani deferred prize mutated inventory")
        return false
      end
      A.need(INV.inventory==old.merge(item=>1),"wrong Hokulani prize")
      true
    end

    def award(s)
      return :already_awarded if s[:crystal]
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) &&
        GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      unless give(CRYSTAL)
        say("Sophocles: Abra espaço na bolsa para o Electrium Z.")
        return :bag_full
      end
      $game_self_switches[[6060,10,"B"]]=true
      record(s,crystal:true)
      $game_map.need_refresh=true
      say("Sophocles: O Electrium Z libera Gigavolt Havoc com um golpe elétrico adequado.")
      :awarded
    end

    def molayne
      @outcome=:blocked
      s=state
      return unless s && s[:crystal]
      e=P::X.actor(6060,[30,72],10,[17,65],[17,66],8,"Alola V01: Molayne com a máscara de Kukui")
      return unless e && e.character_name=="AlolaV01KukuiKanto" &&
        P::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01SophoclesTrial.molayne"],[]])
      return @outcome=:already_given if s[:mask]
      return @outcome=:missing_catalog unless prepare_catalog!
      return @outcome=:bag_full unless give(MASK)
      record(s,mask:true)
      say("Molayne: Kukui esqueceu sua máscara. Leve-a ao Jardim de Malie, por favor.")
      @outcome=:given
    end
  end
end
