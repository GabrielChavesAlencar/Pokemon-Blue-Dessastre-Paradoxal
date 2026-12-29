# INACTIVE representative Artazon East1 extension; reuses exact existing native movement/transfer receipt.
module MapIDPaldeaArtazonAdditionalExits
 extend self
 ROWS=[[8004,29100,104,64,29,63,29,62,8021,45,40,2],[8021,29101,96,52,45,39,45,40,8004,29,62,8],[8004,29102,104,64,30,63,30,62,8021,46,40,2],[8021,29103,96,52,46,39,46,40,8004,30,62,8],[8004,29104,104,64,31,63,31,62,8021,47,40,2],[8021,29105,96,52,47,39,47,40,8004,31,62,8],[8004,29106,104,64,62,26,61,26,8021,56,24,6],[8021,29107,96,52,55,24,56,24,8004,61,26,4],[8004,29108,104,64,62,27,61,27,8021,56,25,6],[8021,29109,96,52,55,25,56,25,8004,61,27,4],[8004,29110,104,64,62,28,61,28,8021,56,26,6],[8021,29111,96,52,55,26,56,26,8004,61,28,4]].map(&:freeze).freeze
 PINS={"Data/blue-paldea-opening/Map8004.rxdata"=>"0813cd7cd61418c80f7773e5cc9dadc03854d7c1cfc4b749af507dc0bf16bb45","Data/blue-paldea-campaign-android/Map8021.rxdata"=>"47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8","Data/blue-mapid-paldea-connections/MapIDPaldeaConnections.rb"=>"2718450f5cd6eb77ca9f27c1f8f81be87e76a6296d38429a7f9161b9f20607a7","Data/blue-mapid-paldea-touch/MapIDPaldeaTouch.rb"=>"7e866a3778f309eb284575ec082b20021eb925171d4893dec28212c357b84645"}.freeze
 def ready?;@ready==true;end
 def yes(x,m);raise "Artazon exit #{m}" unless x;true;end
 # Exact reservation data only: native raid runtime remains intentionally lazy behind Tera gate.
 def raid_rows
   unless @reservation_raid_rows
     path="Data/blue-paldea-tera-raid/VerifiedRaidAnchors.rb"
     return nil unless MapIDPaldeaEventFixes.sha256_file(path)=="63191bf3c34397de45af1161abb3c2f521049ef38f4977480dda06e0d4a4f3d3"
     # Parse the exact local data file in a private namespace; do not mount or activate raid runtime.
     scope=Module.new
     scope.module_eval(File.binread(path),path,1)
     rows=scope.const_get(:MapIDPaldeaRaidVerifiedAnchors,false).const_get(:ROWS,false)
     return nil unless rows.is_a?(Array)&&rows.size==161&&rows.all?{|r|r["engine_verified"]==true&&r["map_id"].is_a?(Integer)&&%w[x y front_x front_y].all?{|k|r[k].is_a?(Integer)}}
     @reservation_raid_rows=rows.map{|r|r.dup.freeze}.freeze
   end
   if defined?(::MapIDPaldeaRaidVerifiedAnchors::ROWS)
     return nil unless ::MapIDPaldeaRaidVerifiedAnchors::ROWS==@reservation_raid_rows
   end
   @reservation_raid_rows
 rescue StandardError,ScriptError
   nil
 end
 def reservation_free?(mid,xy)
   return false unless defined?(PaldeaL6FieldG28::ROWS)&&raid_rows
   PaldeaL6FieldG28::ROWS.none?{|r|r[1]==mid&&[r[5,2],r[7,2]].include?(xy)}&&
     raid_rows.none?{|r|r["map_id"]==mid&&[[r["x"],r["y"]],[r["front_x"],r["front_y"]]].include?(xy)}
 end
 def pair_current_safe?(row)
   return false unless row&&reservation_free?(row[0],row[4,2])&&reservation_free?(row[0],row[6,2])&&reservation_free?(row[8],row[9,2])
   reverse=ROWS.find{|r|r[0]==row[8]&&r[8]==row[0]&&r[6,2]==row[9,2]&&r[9,2]==row[6,2]}
   reverse&&reservation_free?(reverse[0],reverse[4,2])
 end
 module Scope
  def cross?(eid,event)
    row=MapIDPaldeaArtazonAdditionalExits::ROWS.find{|r|$game_map&&r[0]==$game_map.map_id&&r[1]==eid}
    return false if row&&(!MapIDPaldeaArtazonAdditionalExits.ready?||!MapIDPaldeaArtazonAdditionalExits.pair_current_safe?(row))
    super
  end
 end
 def install!
  return true if ready?
  return false if @busy||!defined?(MapIDPaldeaConnections)||!MapIDPaldeaConnections.installed?||!defined?(PaldeaL6FieldG28::ROWS)||!raid_rows
  @busy=true
  begin
   f=MapIDPaldeaEventFixes;c=MapIDPaldeaConnections
   yes(f.installed?&&PINS.all?{|p,h|f.sha256_file(p)==h},"exact prior source pins")
   old=c::NEW_SEAMS;old_rows=f::ROWS;appended=false
   yes(old.size==6&&ROWS.size==12&&ROWS.map{|r|r[0,2]}.uniq.size==12,"six old/new twelve directional lanes")
   new_rows=old_rows.dup
   ROWS.each do |r|
    key=r[0,2].freeze;yes(!new_rows.key?(key)&&!old.any?{|x|x[0,2]==key}&&pair_current_safe?(r),"unique lane plus current item/raid reservations")
    yes(ROWS.any?{|a|a[0]==r[8]&&a[8]==r[0]&&a[6,2]==r[9,2]&&a[9,2]==r[6,2]},"exact reciprocal stance")
    new_rows[key]=c.seam_row(r)
   end
   # Only in-memory append. Original connector rows/events and geometry are unchanged.
   c.send(:remove_const,:NEW_SEAMS);c.const_set(:NEW_SEAMS,(old+ROWS).freeze)
   f.send(:remove_const,:ROWS);f.const_set(:ROWS,new_rows.freeze);appended=true
   c.singleton_class.prepend(Scope) unless c.singleton_class.ancestors.include?(Scope)
   @ready=true
   $map_factory.maps.each{|map|c.mount_new!(map)} if $map_factory&&$map_factory.respond_to?(:maps)
   Paldea02.note("PALDEA_ARTAZON_ADDITIONAL_EXITS_READY 6 reciprocal dry lanes; south/east existing roads; representative East1")
   true
  rescue StandardError,ScriptError=>e
   @ready=false
   if appended
    if $map_factory&&$map_factory.respond_to?(:maps)
     $map_factory.maps.each do |live|
      raw=live.instance_variable_get(:@map)
      ROWS.select{|z|z[0]==live.map_id}.each do |z|
       eid=z[1];name=c.seam_name(z)
       live.events.delete(eid) if live.events[eid]&&live.events[eid].name==name&&[live.events[eid].x,live.events[eid].y]==z[4,2]
       raw.events.delete(eid) if raw&&raw.events[eid]&&raw.events[eid].name==name&&[raw.events[eid].x,raw.events[eid].y]==z[4,2]
      end
     end
    end
    c.send(:remove_const,:NEW_SEAMS);c.const_set(:NEW_SEAMS,old)
    f.send(:remove_const,:ROWS);f.const_set(:ROWS,old_rows)
   end
   Paldea02.fail_at("PALDEA_ARTAZON_ADDITIONAL_EXITS_REFUSED",e);false
  ensure
   @busy=false
  end
 end
 module Boot
  def note(message)
   r=super
   MapIDPaldeaArtazonAdditionalExits.install! if message.to_s.start_with?("PALDEA_CONNECTIONS_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
 def install_boot!
  Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  install!
 end
end
