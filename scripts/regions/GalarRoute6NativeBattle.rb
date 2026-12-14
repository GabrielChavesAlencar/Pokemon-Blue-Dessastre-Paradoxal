# Driver for the two compiled Route 6 trainer battles.
# Requires exact catalog & event witnesses from the isolated game host.
module BlueGalarRoute6NativeBattle
  TYPE=:BLUE_GALAR_ROUTE6_YELL
  NAME="Recruta Rota 6".freeze
  VERSION={yell_one:0,yell_two:1}.freeze

  def self.prepare(owner:,contact:,catalog:,verify_foe:,armed:)
    return nil unless [owner,contact,catalog,verify_foe,armed].all?{|f|f.is_a?(Proc)}
    Driver.new(owner,contact,catalog,verify_foe,armed)
  end

  class Driver
    def initialize(o,c,ca,f,a);@owner,@contact,@catalog,@foe,@armed=o,c,ca,f,a;end
    def install!
      return false if @attempt||!defined?(EventHandlers)||!defined?(TrainerBattle)
      @attempt=true
      EventHandlers.add(:on_start_battle,:blue_galar_route6_start,proc{start_seen})
      EventHandlers.add(:on_end_battle,:blue_galar_route6_end,proc{|r,canlose|end_seen(r,canlose)})
      @installed=true
    end

    def dispatch(key,team,i)
      return nil unless @installed&&!@trial&&VERSION.key?(key)&&defined?(BlueGalarRoute6Story)&&
        BlueGalarRoute6Story::TEAMS[key]==team
      @issued=nil
      own=live_owner
      tmp=$game_temp
      return nil unless own&&tmp&&!tmp.in_battle&&!tmp.waiting_trainer&&tmp.battle_rules.empty?&&
        @contact.call(key,i)==true&&@catalog.call==true
      row=GameData::Trainer.try_get(TYPE,NAME,VERSION.fetch(key))
      return nil unless row&&row.items.empty?
      foe=row.to_trainer
      return nil unless roster(foe)==team&&@foe.call(:before,foe,key,own)==true
      trial={key:key,foe:foe,team:team,own:own,map:$game_map,i:i,starts:0,ends:0,valid:true}
      @trial=trial
      setBattleRule("single")
      won=TrainerBattle.start(foe)
      return nil unless won==true&&trial[:starts]==1&&trial[:ends]==1&&trial[:result]==1&&
        trial[:valid]&&same?(own,live_owner)&&$game_map.equal?(trial[:map])&&@contact.call(key,i)==true
      @issued={key:key,team:team,own:own,result:1}.freeze
    ensure
      if trial&&@trial.equal?(trial)
        @trial=nil
        tmp.clear_battle_rules if tmp.equal?($game_temp)&&!tmp.in_battle
      end
    end

    def witness(key,team,res,own)
      issued,@issued=@issued,nil
      issued&&issued.equal?(res)&&issued[:key]==key&&issued[:team]==team&&same?(issued[:own],own)&&
        same?(own,live_owner)
    end
    private
    def live_owner
      o=@owner.call
      return nil unless @armed.call==true&&o.is_a?(Array)&&o.size==4&&o[0]&&o[1]&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id
      o.dup.freeze
    end
    def same?(a,b);a&&b&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2];end
    def roster(trainer);trainer.party.map{|p|[p.species,p.form,p.level,p.gender]};end
    def start_seen
      t=@trial
      return unless t
      t[:starts]+=1
      t[:valid]&&=$game_map.equal?(t[:map])&&same?(t[:own],live_owner)&&
        @foe.call(:battle,t[:foe],t[:key],t[:own])==true
    end
    def end_seen(result,canlose)
      t=@trial
      return unless t
      t[:ends]+=1
      t[:result]=result
      t[:valid]&&=canlose==false&&$game_map.equal?(t[:map])&&same?(t[:own],live_owner)
    end
  end
  private_constant :Driver
end
