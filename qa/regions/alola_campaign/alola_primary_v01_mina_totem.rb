# frozen_string_literal: true
require_relative "alola_primary_v01_final_petals"
module BlueAlolaV01MinaTotem
  T=BlueAlolaV01MinaTrial; A=T::A; W=T::W
  CRYSTAL=:FAIRIUMZ
  PROFILE=[:RIBOMBEE,0,55,1,:SHIELDDUST,[:BUGBUZZ,:DRAININGKISS,:QUIVERDANCE,:DAZZLINGGLEAM].freeze,:OCCABERRY].freeze
  AURA=[:ATTACK,2,:DEFENSE,2,:SPECIAL_ATTACK,2,:SPECIAL_DEFENSE,2,:SPEED,2].freeze
  ALLIES=[
    {species: :PELIPPER,form:0,level:52,ability: :DRIZZLE,moves:[:STOCKPILE,:SCALD,:SPITUP,:SEEDBOMB].freeze},
    {species: :BLISSEY,form:0,level:53,gender:1,ability: :SERENEGRACE,moves:[:HEALPULSE,:LIGHTSCREEN,:HELPINGHAND,:DAZZLINGGLEAM].freeze}
  ].freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ready?; T.done?(:purple); end
    def hapu_ready?; T.done?(:fairium) && $bag.has?(CRYSTAL); end
    def mina
      return :blocked unless ready? && T.owns?
      case T.next_step
      when :rainbow then make_flower
      when :won_totem then say("Mina: O aroma trouxe Ribombee. Vá até a área central."); :choose_ribombee
      when :fairium then reward
      else :already_complete
      end
    end
    def make_flower
      return :missing_catalog unless T.prepare_catalog!
      petals=T::PETALS.reject { |k| k==:rainbow }.values.map(&:first)
      flower=T::PETALS[:rainbow][0]
      bag=$bag
      return :missing_petals unless petals.all? { |id| bag.quantity(id)==1 }
      changed=[]
      before=bag.quantity(flower)
      granted=false
      begin
        petals.each do |id|
          if !bag.remove(id,1)
            raise "The final petal inventory changed unexpectedly"
          end
          changed<<id
        end
        granted=(before>0 || (bag.can_add?(flower,1) && bag.add(flower,1)))
        return :bag_full unless granted
        T.step(:rainbow)
      ensure
        unless T.done?(:rainbow)
          bag.remove(flower,1) if granted && before==0
          A.need(changed.all? { |id| bag.add(id,1) },"Mina could not restore the seven petals")
        end
      end
      $game_self_switches[[6111,3,"B"]]=true
      $game_map.refresh
      say("Mina: Fiz a Flor Arco-íris com as sete pétalas. Agora espere: ela vai atrair o Totem!")
      :rainbow
    end
    def owns?
      e=T::X.actor(6111,[23,18],3,[11,11],[11,12],8,"Alola V01: Totem Ribombee na casa-barco")
      e && e.character_name=="Followers/RIBOMBEE" &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MinaTotem.totem"],[]])
    end
    def totem
      @outcome=:blocked
      flower=T::PETALS[:rainbow][0]
      return unless ready? && owns? && T.next_step==:won_totem && $bag.has?(flower)
      result=W.play([:mina,:ribombee],PROFILE,owner:proc { owns? && T.next_step==:won_totem },
        aura:AURA,allies:ALLIES,adaptive_sos:true,force_secondary_if_swapped:true)
      return @outcome=result unless result==:won
      T.step(:won_totem)
      $game_self_switches[[6111,3,"D"]]=true
      $game_map.refresh
      say("Ribombee retorna à floresta. Fale outra vez com Mina.")
      @outcome=:won
    end
    def reward
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      return :bag_full unless $bag.has?(CRYSTAL) || ($bag.can_add?(CRYSTAL,1) && pbReceiveItem(CRYSTAL,1))
      T.step(:fairium)
      say("Mina: Você concluiu a última prova. Leve o Fairium Z. Hapu espera na Ilha Exeggutor para a Grande Prova.")
      :fairium
    end
  end
end
