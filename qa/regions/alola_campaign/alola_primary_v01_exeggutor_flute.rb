# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_rescue"
module BlueAlolaV01ExeggutorFlute
  P=BlueAlolaV01ExeggutorRescue
  H=BlueAlolaV01HapuCeremony
  X=P::X
  L=P::L
  A=P::A
  D=P::F::D
  INV=D::INV
  FIELD=:@blue_alola_v01_exeggutor_flute
  FLUTES={
    "ULTRA_SUN"=>[:ALOLA_USUM_SUN_FLUTE,"Sun Flute"],
    "ULTRA_MOON"=>[:ALOLA_USUM_MOON_FLUTE,"Moon Flute"],
  }.freeze
  ACTORS={
    up:[6,[24,23],[24,24],"Exeggutor ao pé do patamar","Followers/EXEGGUTOR_1"],
    down:[7,[21,8],[21,9],"Exeggutor no patamar superior","Followers/EXEGGUTOR_1"],
    take:[8,[19,5],[19,6],"Pedestal da flauta da versão",""],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ask(text); pbConfirmMessage(text); end
    def flute; FLUTES[H::M.edition]; end
    def state
      return nil unless P.cleared? && flute
      n=$PokemonGlobal.instance_variable_get(FIELD) || 0
      n if [0,1,2].include?(n)
    end
    def record(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def owned?; state==2 && $bag.has?(flute[0]); end
    def prepare_catalog!
      exemplar=GameData::Item.try_get(:TOWNMAP)
      return false unless exemplar && exemplar.is_key_item?
      FLUTES.values.all? do |id,name|
        unless GameData::Item.exists?(id)
          GameData::Item.register(id:id,real_name:name,real_name_plural:name,pocket:exemplar.pocket,price:0,sell_price:0,
            consumable:false,show_quantity:false,flags:["KeyItem"],real_description:"Flauta cerimonial de Alola, guardada no pedestal de Exeggutor Island.")
        end
        entry=GameData::Item.get(id)
        entry.is_key_item? && !entry.consumed_after_use? && entry.pocket==exemplar.pocket
      end
    end
    def owns?(k)
      i,xy,at,label,sprite=ACTORS.fetch(k)
      e=X.actor(6078,[52,43],i,xy,at,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ExeggutorFlute.#{k}"],[]])
    end
    def lift_ready?(k)
      state && owns?(k) && !$PokemonGlobal.surfing && !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
    end
    def up
      @outcome=:blocked
      return unless lift_ready?(:up)
      return @outcome=:declined unless ask("Subir com a ajuda de Exeggutor?")
      return unless lift_ready?(:up)
      say("O Exeggutor abaixa o pescoço para erguer você até o patamar.")
      record(1) if state==0
      D.transfer(6078,20,8,8)
      @outcome=:lifted
    end
    def down
      @outcome=:blocked
      return unless lift_ready?(:down) && state>=1
      return @outcome=:declined unless ask("Descer com a ajuda de Exeggutor?")
      return unless lift_ready?(:down) && state>=1
      D.transfer(6078,24,24,2)
      @outcome=:lowered
    end
    def take
      @outcome=:blocked
      return unless state && state>=1 && owns?(:take)
      return @outcome=:already_taken if owned?
      return unless state==1
      return @outcome=:missing_catalog unless prepare_catalog!
      id,name=flute
      return @outcome=:declined unless ask("Retirar a #{name} do pedestal?")
      return unless owns?(:take) && state==1
      inv=INV.inventory
      unless $bag.has?(id) || ($bag.can_add?(id,1) && pbReceiveItem(id,1))
        A.need(INV.inventory==inv,"full bag lost the edition flute")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==inv.merge(id=>[inv.fetch(id,0),1].max),"edition flute duplicated")
      record(2)
      say("Lillie: Com a sua flauta e a minha, podemos seguir para o cânion e o altar.")
      @outcome=:obtained
    end
  end
end
