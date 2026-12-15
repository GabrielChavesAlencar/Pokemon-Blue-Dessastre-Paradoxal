# Read-only check against the exact native donor PBS definitions.
require_relative "paldea_blueberry_elite_roster"
module PaldeaIndigoUnderdepths; end
require_relative "paldea_indigo_crystal_battles"
require_relative "paldea_indigo_stellar_policy"
require_relative "paldea_indigo_stellar_native"
p=ARGV.fetch(0)
def pbs(p,key)
  Dir.glob(File.join(p,"#{key}*.txt")).sort.to_h { |x| [x,File.open(x,"r:bom|utf-8",&:read)] }.
    values.flat_map { |s| s.split(/^\[([A-Z0-9_]+(?:,\s*\d+)?)\]\s*$/).drop(1).each_slice(2).to_a }.to_h
end
species=pbs(p,"pokemon")
items=pbs(p,"items")
moves=pbs(p,"moves")
abilities=pbs(p,"abilities")
types=pbs(p,"types")
r=PaldeaBlueberryEliteRoster
n=0
r::TEAMS.each do |key,roster|
  roster.each do |sp,_level,a,ms,item,tera,form,_gender|
    n+=1
    names=[[sp,species],[a,abilities],[item,items],*ms.map { |m| [m,moves] }]
    names<<[tera,types] if tera
    names.each { |id,db| abort "#{key}: missing #{id}" unless db.key?(id.to_s) }
    abort "#{key}: missing #{sp} form #{form}" if form!=0 && !species.key?("#{sp},#{form}")
  end
end
{TM207: :TEMPERFLARE,TM225: :HARDPRESS,TM227: :ALLURINGVOICE,TM226: :DRAGONCHEER}.each do |i,m|
  abort "Wrong TM #{i}" unless items.fetch(i.to_s).match?(/^Move\s*=\s*#{m}\s*$/)
end
abort "Missing Stellar" unless types.key?("STELLAR")
abort "Missing Indigo Disk" unless items.key?("INDIGODISK")
PaldeaIndigoCrystalBattles::DATA.each do |sp,(a,ms,_g)|
  [[sp,species],[a,abilities],*ms.map { |m| [m,moves] }].each do |id,db|
    abort "Crystal blocker #{sp}: missing #{id}" unless db.key?(id.to_s)
  end
end
PaldeaIndigoStellarNative::ALLY.values.flatten(1).each do |sp,_lv,a,ms,_held,_tera,form,_gender|
  [[sp,species],[a,abilities],*ms.map { |m| [m,moves] }].each do |id,db|
    abort "Finale ally #{sp}: missing #{id}" unless db.key?(id.to_s)
  end
  abort "Finale ally missing form #{sp},#{form}" unless form.zero? || species.key?("#{sp},#{form}")
end
abort "Terapagos forms missing" unless %w[TERAPAGOS TERAPAGOS,1 TERAPAGOS,2].all? { |s| species.key?(s) }
abort "Terapagos abilities missing" unless %w[TERASHIFT TERASHELL TERAFORMZERO].all? { |s| abilities.key?(s) }
abort "Terapagos moves missing" unless %w[TERASTARSTORM ZENHEADBUTT EARTHPOWER WATERPULSE].all? { |s| moves.key?(s) }
puts "INDIGO_DONOR_PBS_OK #{n} party entries, four native TM bindings, Stellar and Indigo Disk"
