# frozen_string_literal: true
require_relative "alola_primary_v01_aether_visit"
require_relative "alola_primary_v01_owned_wild"

module BlueAlolaV01FirstNihilego
  P=BlueAlolaV01AetherVisit
  W=BlueAlolaV01OwnedWild
  A=P::A
  INV=P::P::O::INV
  FIELD=:@blue_alola_v01_nihilego_first_visit
  TM=:ALOLA_USUM_TM29_PSYCHIC
  FOE=[:NIHILEGO,0,27,2,:BEASTBOOST,[:CLEARSMOG,:PSYWAVE,:HEADBUTT,:VENOSHOCK],nil].freeze
  class << self
    attr_reader :outcome
    def say(line); P.say(line); end
    def ask; pbConfirmMessage("Uma criatura desconhecida saiu da fenda. Você vai enfrentá-la?"); end

    def state
      return nil unless P.state==4
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def store(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def warded?; state && state>=1; end
    def ulaula_requested?; state && state>=2; end

    def prepare_catalog!
      return false unless BlueAlolaV01LushTotem.prepare_catalog! && GameData::Move.exists?(:PSYCHIC) &&
        (stock=GameData::Item.try_get(:TM29))
      if !GameData::Item.exists?(TM)
        GameData::Item.register(id:TM,real_name:"TM29 (Alola)",real_name_plural:"TMs29 (Alola)",
          pocket:stock.pocket,price:0,sell_price:0,field_use:3,consumable:false,show_quantity:false,
          move: :PSYCHIC,real_description:"Ensina Psychic. Máquina regional recebida de Wicke.")
      end
      GameData::Item.get(TM).is_TM? && GameData::Item.get(TM).move==:PSYCHIC &&
        GameData::Item.get(:TM29).equal?(stock)
    end

    def interact
      n=state
      return :blocked unless n && P.owns?(:lusamine)
      if n>=1
        say("Lusamine: Wicke se despede de vocês nas docas. Continuem o desafio das ilhas.")
        return :already_defended
      end
      say("O jardim tremeu. Uma Ultra Wormhole se abriu sobre a área de conservação.")
      return :declined unless ask
      seen=$player.seen?(:NIHILEGO)
      caught=$player.owned?(:NIHILEGO)
      result=W.play(:first_nihilego,FOE,owner: -> { P.owns?(:lusamine) && state==0 },
        aura:[:DEFENSE,2],masked:true)
      A.need($player.seen?(:NIHILEGO)==seen && $player.owned?(:NIHILEGO)==caught,
        "first Aether ultra encounter incorrectly registered or caught a species")
      return result unless result==:won
      root=BlueAlolaV01Route5Story.state
      pair=BlueAlolaV01Route2Recon::PAIRS[root && root["edition"]]
      return :unexpected_edition unless pair
      store(1)
      say("Lusamine: Aquela criatura é uma Ultra Beast. Talvez estivesse ferida e assustada.")
      say("Os visitantes da Ultra Recon Squad se apresentam: #{pair.join(" e ")}.")
      say("#{pair.first}: Necrozma tomou a luz do nosso mundo. Não podemos permitir que o mesmo aconteça com Alola.")
      say("Lusamine: Obrigada por nos ajudar. Wicke vai encontrar você e Hau nas docas.")
      :won
    end

    def owns_wicke?
      e=P::X.actor(6088,[37,23],3,[30,18],[31,18],4,"Alola V01: Wicke na despedida Aether")
      e && e.character_name=="NPC_USUM_Aether_Foundation_Employee_Woman" &&
        P::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01FirstNihilego.wicke"],[]])
    end

    def wicke
      @outcome=:blocked
      return unless warded? && owns_wicke?
      if state==1
        say("Wicke: Obrigada por proteger a presidente. A próxima parada do barco é Ula'ula.")
        store(2)
      end
      if state==3
        return @outcome=BlueAlolaV01UlaulaArrival.board if defined?(BlueAlolaV01UlaulaArrival)
        return @outcome=:already_given
      end
      return @outcome=:missing_catalog unless prepare_catalog!
      old=INV.inventory
      unless old.fetch(TM,0)>0 || ($bag.can_add?(TM,1) && $bag.add(TM,1))
        A.need(INV.inventory==old,"Wicke changed inventory with a full bag")
        say("Wicke: Sua máquina fica comigo até você abrir espaço na bolsa.")
        return @outcome=:bag_full
      end
      store(3)
      say("Wicke: Este TM29 de Alola ensina Psychic. Boa viagem!")
      @outcome=:given
    end
  end
end
