# What is this?
This is a proxy CDN testing server that lets you test your site or design against the possible ways a CDN might fail you.

It is not for testing a CDN. 

# Why?
During development and release, it is often assumed that a CDN will always work as expected. This tool allows you to simulate various CDN failure scenarios to ensure your site or design can handle unexpected situations. This assumption can (will) be incorrect at times.

This tool asks you to consider the failed states of your designs:
 - What if this file is missing?
 - What if this file is empty?
 - What if this file is malformed?
 - What if the response is slow?
 - What if the CDN is down?
 - What if the CDN is overloaded?
 - What if the connection is slow to respond?
 - What if...

The hope is that you (the designed/developer) will be able to build more resilient and better products because of the answers you would have from these questions.

Consider this scenario:
You have produced some lovely wireframes and graphics for your new product. Development is proceeding nicely on the local machine where you have services running locally.
Everything has millisecond response times and latency.
Images load immediately. Fonts load immediately. CSS loads immediately.

No reflowing as images load before the user has focused on the page. No FOUC as the font files are loaded without delay. Guaranteed reliability of resources.

But what if they were not?
What if the user was on a slow connection? What if the CDN was overloaded? What if the connection was slow to respond?

This asks you to consider these issues earlier in the process. When there is time to think about them. Time to work with them. Time to solve them.

# What options does it offer?
 - Tune the time-to-first-byte (TTFB) of a response
 - Tune the bandwidth of a response
 - Randomly return 403 for a response
 - Randomly return 404 for a response
 - Force a 403 for specific files

# Dependencies
 - Python 3.14+ (might be earlier, but that is not guaranteed)

# Running this
Use `uv` to build and run this.

`cd <SimpleAssetServer directory>`

`uv tool install SimpleAssetServer`
 
This should put it in your path and let you run it in any directory you want.

Go to your media files directory
`cd <directory with your media files>`

Then run it
`simpleassetserver` (assuming all the defaults)

You should see `Serving HTTP on :: port 7500 (http://[::]:7500/) ...`

Then request against it as you would normally. e.g. myfile.jpg
`curl http://localhost:7500/myfile.jpg`

In the server output you should see something like this:
`::1 - - [date and time] "GET /myfile.jpg HTTP/1.1" 200 -`


# Parameters
 - `simpleassetserver [port:7500]`: Port to listen on
 - `simpleassetserver --directory <path>`: Override the default path (current directory) with the supplied one
 - `simpleassetserver --ttfb xxx`: Delay forthe first byte response time in milliseconds
 - `simpleassetserver --bandwidth xxx`: Response rate of the request. Tries to do some parsing or just use the raw bytes as input.
 - `simpleassetserver --bind <address>`: The address interface to dind to (ipv4 or ipv6)
 - `simpleassetserver --missing-rate <percent>`: Randomly respond with 404 for a percentage of requests, not deterministic
 - `simpleassetserver --missing file.ext`: Force a 404 on a specific file, can be resued as a list `simpleassetserver --missing file.ext --missing file2.ext`
 - `simpleassetserver --block file.ext`: Force a 403 on a specific file or repeat for more than one file.

They can be combined of course:

`simpleassetserver --ttfb 100 --bandwidth 1000 --missing-rate 23 ...`
