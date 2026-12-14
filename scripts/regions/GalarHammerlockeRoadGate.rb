# Receipt-based road doors. No unauthenticated teleport, event or encounter hook.
module BlueGalarHammerlockeRoadGate
  R={city_west:[7005,7550,:route6_east,7016],route6_east:[7016,7555,:city_west,7005],
    city_east:[7005,7552,:route7_west,7017],route7_west:[7017,7553,:city_east,7005]}
    .transform_values(&:freeze).freeze
  OPP={4=>6,6=>4}.freeze
  PINS={}.freeze
  STORE=:@blue_galar_hammerlocke_verified_road_visits_v1

  def self.mount!(cohort:,rows:,pins:,owner:,qualified:,vault:,opal:,attest:,isolated:)
    return false if @active||!PINS.key?(cohort)||!rows.is_a?(Hash)||rows.keys.sort!=R.keys.sort||
      !pins.is_a?(Hash)||pins.keys.sort!=[7005,7016,7017]||!pins.values.all?{|v|v.is_a?(String)&&v.match?(/\A[0-9a-f]{64}\z/)}||
      ![owner,qualified,vault,opal,attest,isolated].all?{|fn|fn.is_a?(Proc)}||isolated.call!=true
    mapped=rows.to_h do |k,v|
      return false unless v.is_a?(Hash)&&v.keys.sort==[:cap,:face,:id,:map,:stand,:target]&&
        v.values_at(:map,:id)==R[k].first(2)&&[v[:cap],v[:stand]].all?{|a|
        a.is_a?(Array)&&a.size==2&&a.all?{|n|n.is_a?(Integer)&&n>=0}}&&OPP.key?(v[:face])&&
        v[:cap]==[v[:stand][0]+(v[:face]==4 ? -1 : 1),v[:stand][1]]
      [k,v.transform_values{|x|x.is_a?(Array) ? x.dup.freeze : x}.freeze]
    end.freeze
    return false unless mapped.all?{|k,v|
      peer=mapped[R[k][2]]; v[:target]==[peer[:map],*peer[:stand],OPP[peer[:face]]]}
    data=mapped.sort.map{|k,v|[k,v[:map],v[:id],*v[:cap],*v[:stand],v[:face],*v[:target],pins[v[:map]]].join(",")}
    return false unless BlueGalarRailEngineEnvelope.sha256("galar:g04:hammerlocke-roads:v1\n"+data.join("\n"))==PINS[cohort]
    o=Host.new(cohort,mapped,pins.transform_values{|v|v.dup.freeze}.freeze,owner,qualified,vault,opal,attest,isolated)
    return false unless o.bind
    @active=o
    true
  end
  def self.active;@active;end

  class Host
    def initialize(cohort,rows,pins,owner,qualified,vault,opal,attest,isolated)
      @cohort,@rows,@pins,@owner,@qualified,@vault,@opal,@attest,@isolated=cohort,rows,pins,owner,qualified,vault,opal,attest,isolated
    end
    def bind
      return false unless BlueGalarNativeActionTransit.installed?
      BlueGalarNativeActionTransit.configure!(scope: :hammerlocke_roads,cohort:@cohort,
        verify:method(:verify).to_proc,accepted:method(:accepted).to_proc)==true
    end
    def authorize!(k,i)
      who=identity
      return false unless who&&@rows.key?(k)&&permit?(k,who)&&contact?(k,i)
      BlueGalarNativeActionTransit.arm(:hammerlocke_roads,
        {key:k,source:$game_map,target:@rows[k][:target],identity:who,interpreter:i}.freeze)
    end

    private
    def identity
      who=@owner.call
      return nil unless @isolated.call==true&&who.is_a?(Array)&&who.size==4&&$player&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&who[2]==$player.id&&
        who[3].is_a?(Integer)&&@qualified.call(who)==true
      who.dup.freeze
    end
    def visits(who)
      default=[1,who[2],who[3],false,false].freeze
      return default unless who[0].instance_variable_defined?(STORE)
      v=who[0].instance_variable_get(STORE)
      v if v.is_a?(Array)&&v.size==5&&v[0,3]==default[0,3]&&v[3,2].all?{|b|b==true||b==false}
    end
    def permit?(key,w)
      prev=visits(w)
      return false unless prev
      case key
      when :city_west then @vault.call(w[0])==true
      when :route6_east then prev[3]==true
      when :city_east then @opal.call(w[0])==true
      when :route7_west then prev[4]==true
      else false
      end
    end
    def contact?(key,i)
      m=$game_map
      d=@rows[key]
      return false unless d&&m&&m.map_id==d[:map]&&@attest.call(m,d[:map],@pins[d[:map]])==true&&i&&
        $game_system&&i.equal?($game_system.map_interpreter)&&i.running?&&$game_temp&&!$game_temp.in_battle&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[*d[:stand],d[:face]]
      e=i.get_self
      e&&e.equal?(m.events[d[:id]])&&e.id==d[:id]&&e.map_id==d[:map]&&e.trigger==0&&
        e.name=="GALAR_HAMMERLOCKE_ROADS_"+key.to_s.upcase&&[e.x,e.y]==d[:cap]&&e.list.equal?(i.instance_variable_get(:@list))
    end
    def verify(phase,t,w)
      key=t[:key]
      return false unless t[:identity].equal?(w)&&identity==w&&permit?(key,w)
      case phase
      when :arm,:depart then contact?(key,t[:interpreter])==true
      when :arrival then @attest.call($game_map,t[:target][0],@pins[t[:target][0]])==true
      else false
      end
    end
    def accepted(c)
      t=c[:ticket];w=c[:owner]
      return false unless c[:scope]==:hammerlocke_roads&&c[:cohort]==@cohort&&t&&w&&
        c[:native_map].equal?($game_map)&&c[:at]==t[:target]&&verify(:arrival,t,w)
      key=t[:key]
      row=visits(w)
      if [:city_west,:city_east].include?(key)
        updated=row.dup
        updated[key==:city_west ? 3 : 4]=true
        w[0].instance_variable_set(STORE,updated.freeze)
      end
      true
    end
  end
  private_constant :Host
end
